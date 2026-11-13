"""Serve the local DXF inspection window on IPv4 loopback."""

import argparse
import json
import secrets
from hmac import compare_digest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from re import fullmatch
from threading import BoundedSemaphore

from .drawing_assistant import execute
from .dxf_crosscheck_job import build_crosscheck_outputs
from .dxf_file_job import MAX_INPUT_BYTES, build_dxf_outputs

_FRONTEND = Path(__file__).resolve().parents[1] / "frontend"
_FIXTURES = Path(__file__).resolve().parent / "fixtures"
_SAMPLES = {
    "/sample-architecture": "architecture-columns-r2000.dxf",
    "/sample-structure": "structure-columns-r2000.dxf",
    "/sample-dimensions": "dimensions-r2000.dxf",
}
_CAD = _FRONTEND / "cad" / "dist"
_ASSETS = {
    "/studio": ("studio.html", "text/html"),
    "/studio.js": ("studio.js", "text/javascript"),
    "/studio.css": ("studio.css", "text/css"),
    "/": ("index.html", "text/html"),
    "/app.js": ("app.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
}


def create_server(port: int) -> ThreadingHTTPServer:
    """Create a loopback-only server with a token unique to this instance."""
    token = secrets.token_urlsafe(32)
    slots = BoundedSemaphore(2)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            pass

        def setup(self) -> None:
            self.request.settimeout(10)
            super().setup()

        def _send(self, status: int, body: bytes, media_type: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", f"{media_type}; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; script-src 'self'; "
                + ("style-src 'self' 'unsafe-inline'; worker-src 'self' blob:; img-src 'self' data: blob:; "
                   if self.path == "/studio" else "style-src 'self'; ")
                +
                "connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'",
            )
            self.end_headers()
            self.wfile.write(body)

        def _json(self, status: int, value: dict) -> None:
            body = json.dumps(value, ensure_ascii=False).encode("utf-8")
            self._send(status, body, "application/json")

        def _error(self, status: int, message: str) -> None:
            self.close_connection = True
            self._json(status, {"error": message})

        def _valid_host(self) -> bool:
            if self.headers.get_all("Host") == [f"127.0.0.1:{self.server.server_port}"]:
                return True
            self._error(403, "نشانی میزبان معتبر نیست.")
            return False

        def do_GET(self) -> None:
            if not self._valid_host():
                return
            if self.path == "/session":
                self._json(200, {"csrf": token})
            elif self.path in _SAMPLES:
                self._send(200, (_FIXTURES / _SAMPLES[self.path]).read_bytes(), "application/octet-stream")
            elif self.path.startswith("/cad/"):
                relative = self.path.removeprefix("/cad/")
                if not fullmatch(r"(?:assets/)?[A-Za-z0-9_-]+\.(?:js|txt|css)", relative):
                    self._error(404, "مسیر پیدا نشد.")
                    return
                asset = _CAD / relative
                if not asset.is_file():
                    self._error(404, "نمایشگر CAD ساخته نشده است.")
                    return
                media = {".js": "text/javascript", ".css": "text/css", ".txt": "text/plain"}
                self._send(200, asset.read_bytes(), media[asset.suffix])
            elif self.path in _ASSETS:
                filename, media_type = _ASSETS[self.path]
                self._send(200, (_FRONTEND / filename).read_bytes(), media_type)
            else:
                self._error(404, "مسیر پیدا نشد.")

        def do_POST(self) -> None:
            if not self._valid_host():
                return
            if self.path not in {"/analyze", "/crosscheck", "/studio-api"}:
                self._error(404, "مسیر پیدا نشد.")
                return
            if self.headers.get_all("Origin") != [f"http://127.0.0.1:{self.server.server_port}"]:
                self._error(403, "مبدأ درخواست معتبر نیست.")
                return
            tokens = self.headers.get_all("X-CSRF-Token", [])
            if len(tokens) != 1 or not compare_digest(tokens[0].encode("latin-1"), token.encode()):
                self._error(403, "توکن درخواست معتبر نیست. صفحه را تازه کنید.")
                return
            lengths = self.headers.get_all("Content-Length", [])
            if (
                "Transfer-Encoding" in self.headers
                or len(lengths) != 1
                or not lengths[0].isascii()
                or not lengths[0].isdigit()
                or len(lengths[0]) > 20
            ):
                self._error(400, "اندازهٔ درخواست معتبر نیست.")
                return
            length = int(lengths[0])
            if self.path == "/studio-api":
                self._studio(length)
                return
            if length > MAX_INPUT_BYTES:
                self._error(413, "حداکثر اندازهٔ فایل ۲٬۰۰۰٬۰۰۰ بایت است.")
                return
            if self.headers.get_all("Content-Type") != ["application/octet-stream"]:
                self._error(415, "بدنهٔ درخواست باید بایت‌های فایل باشد.")
                return
            names = self.headers.get_all("X-DXF-Filename", [])
            try:
                if len(names) != 1:
                    raise ValueError
                filename = bytes.fromhex(names[0]).decode("utf-8")
            except ValueError:
                self._error(400, "نام فایل DXF معتبر نیست.")
                return

            try:
                data = self.rfile.read(length)
            except OSError:
                self._error(400, "دریافت فایل کامل نشد.")
                return
            if len(data) != length:
                self._error(400, "دریافت فایل کامل نشد.")
                return
            try:
                if self.path == "/crosscheck":
                    values = []
                    for name in ("X-Association-Tolerance", "X-Measurement-Tolerance", "X-Input-SHA256"):
                        header = self.headers.get_all(name, [])
                        if len(header) != 1 or len(header[0]) > 64:
                            raise ValueError
                        values.append(header[0])
                    association, measurement, digest = values
                    if not fullmatch("[0-9a-f]{64}", digest):
                        raise ValueError
                    outputs = build_crosscheck_outputs(
                        data, filename, association_tolerance=float(association),
                        measurement_tolerance=float(measurement), expected_sha256=digest,
                    )
                else:
                    outputs = build_dxf_outputs(data, filename)
            except ValueError:
                message = (
                    "فایل باید با تحلیل فعلی یکسان و تلرانس‌ها متناهی و نامنفی باشند."
                    if self.path == "/crosscheck" else "نام فایل یا محتوای DXF معتبر نیست."
                )
                self._error(400, message)
                return
            self._json(200, {name: content.decode("utf-8") for name, content in outputs.items()})

        def _studio(self, length: int) -> None:
            if length > 5_350_000:
                self._error(413, "حجم درخواست بیش از حد مجاز است.")
                return
            if self.headers.get_all("Content-Type") != ["application/json"]:
                self._error(415, "درخواست JSON لازم است.")
                return
            if not slots.acquire(blocking=False):
                self._error(429, "سرویس مشغول است.")
                return
            try:
                data = self.rfile.read(length)
                if len(data) != length:
                    raise ValueError
                result = execute(json.loads(data))
            except (ValueError, KeyError, TypeError, AttributeError, ArithmeticError, OSError):
                self._error(400, "فایل یا تنظیمات درخواست معتبر نیست.")
            else:
                self._json(200, result)
            finally:
                slots.release()

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    with create_server(args.port) as server:
        print(f"http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
