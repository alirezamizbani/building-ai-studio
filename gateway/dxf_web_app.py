"""Serve the local DXF inspection window on IPv4 loopback."""

import argparse
import json
import secrets
import signal
from hmac import compare_digest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from re import fullmatch

from .dxf_crosscheck_job import build_crosscheck_outputs
from .dxf_file_job import MAX_INPUT_BYTES, build_dxf_outputs

_FRONTEND = Path(__file__).resolve().parents[1] / "frontend"
_ASSETS = {
    "/": ("index.html", "text/html"),
    "/app.js": ("app.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
}


def create_server(
    port: int, *, plan_studio: bool = False, cad_output: Path | None = None,
    engine_result: Path | None = None, engine_output: Path | None = None, engine_config: Path | None = None
) -> ThreadingHTTPServer:
    """Create a loopback-only server with a token unique to this instance."""
    from .engine_preview import engine_page, preview_snapshot
    from .engine_service import EngineService

    engines = EngineService(engine_output, json.loads(engine_config.read_text(encoding="utf-8")) if engine_config else None) if plan_studio and engine_output else None
    engine_snapshot = preview_snapshot(engine_result) if plan_studio else None
    token = secrets.token_urlsafe(32)
    plans = None
    sites = None
    cad = None
    assets = dict(_ASSETS)
    if plan_studio:
        from .plan_service import PlanService
        from .site_service import SiteService

        plans = PlanService()
        sites = SiteService(plans)
        if cad_output is not None:
            from .cad_service import CadService

            cad = CadService(cad_output)
        assets.update(
            {
                "/plan/": ("plan.html", "text/html"),
                "/plan/app.js": ("plan.js", "text/javascript"),
                "/plan/site.js": ("site.js", "text/javascript"),
                "/plan/style.css": ("plan.css", "text/css"),
                "/plan/engines.js": ("engines.js", "text/javascript"),
            }
        )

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
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; script-src 'self'; style-src 'self'; "
                "connect-src 'self'; img-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'",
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
            if plans and self.path.startswith("/plan/") and self.path not in assets:
                from .plan_service import JOB_ROUTE, PlanError, default_brief

                try:
                    from .cad_service import CAD_ROUTE

                    if self.path == "/plan/engines/status":
                        self._json(200, engines.inventory() if engines else {"engines":[],"disabled":"Launch with --engine-output"})
                    elif self.path == "/plan/engines/":
                        self._send(200, engine_page(engine_snapshot), "text/html")
                    elif self.path == "/plan/engines/catalog.json":
                        from building_ai.design.engines import catalog
                        self._json(200, {"engines": catalog()})
                    elif engine_snapshot and self.path == "/plan/engines/preview.svg":
                        self._send(200, engine_snapshot["svg"], "image/svg+xml")
                    elif engine_snapshot and self.path in {"/plan/engines/proposal.json", "/plan/engines/validation.json"}:
                        key = "proposal" if self.path.endswith("proposal.json") else "validation"
                        self._json(200, engine_snapshot[key])
                    elif self.path == "/plan/cad/jobs":
                        self._json(
                            200, cad.list() if cad else {"enabled": False, "jobs": []}
                        )
                    elif cad and (match := CAD_ROUTE.fullmatch(self.path)):
                        ident, name = match.groups()
                        if name:
                            body, media = cad.file(ident, name)
                            self._send(200, body, media)
                        else:
                            self._json(200, cad.get(ident))
                    elif self.path == "/plan/brief":
                        self._json(
                            200,
                            {"brief": default_brief(), "interactive_undo": "DEFERRED"},
                        )
                    elif match := fullmatch(r"/plan/design/([0-9a-f]{32})(?:/(download|site.svg|source.dxf))?", self.path.split("?", 1)[0]):
                        ident, resource = match.groups()
                        if resource == "download":
                            body, media, _ = sites.download(ident)
                            self._send(200, body, media)
                        elif resource == "source.dxf":
                            self._send(200, sites.source_file(ident), "application/octet-stream")
                        elif resource == "site.svg":
                            self._send(200, sites.svg(ident), "image/svg+xml")
                        else:
                            self._json(200, sites.get(ident))
                    elif match := JOB_ROUTE.fullmatch(self.path):
                        ident, name = match.groups()
                        if name:
                            body, media = plans.file(ident, name)
                            self._send(200, body, media)
                        else:
                            self._json(200, plans.get(ident))
                    else:
                        self._error(404, "مسیر پیدا نشد.")
                except PlanError as error:
                    self._error(error.status, str(error))
                return
            if self.path == "/session":
                self._json(200, {"csrf": token})
            elif self.path in assets:
                filename, media_type = assets[self.path]
                body = (_FRONTEND / filename).read_bytes()
                if self.path == "/" and plans:
                    body = body.replace(
                        b"<main>",
                        '<main><nav><a href="/plan/">تولید پلان مفهومی</a></nav>'.encode(),
                        1,
                    )
                self._send(200, body, media_type)
            else:
                self._error(404, "مسیر پیدا نشد.")

        def do_POST(self) -> None:
            if not self._valid_host():
                return
            is_engine = engines is not None and self.path == "/plan/engines/probe"
            is_plan = plans is not None and self.path in {"/plan/jobs", "/plan/design"}
            is_site = plans is not None and self.path == "/plan/site"
            from .cad_service import BUILD_ROUTE
            build = BUILD_ROUTE.fullmatch(self.path) if cad else None
            if self.path not in {"/analyze", "/crosscheck"} and not is_plan and not is_site and not build and not is_engine:
                self._error(404, "مسیر پیدا نشد.")
                return
            if self.headers.get_all("Origin") != [
                f"http://127.0.0.1:{self.server.server_port}"
            ]:
                self._error(403, "مبدأ درخواست معتبر نیست.")
                return
            tokens = self.headers.get_all("X-CSRF-Token", [])
            if len(tokens) != 1 or not compare_digest(
                tokens[0].encode("latin-1"), token.encode()
            ):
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
            if is_engine:
                if length > 4096 or self.headers.get_all("Content-Type") != ["application/json"]:
                    self._error(400, "درخواست باید JSON کوچک باشد.")
                    return
                try:
                    payload = json.loads(self.rfile.read(length))
                    if not isinstance(payload, dict) or set(payload) != {"engine_id"} or not isinstance(payload["engine_id"], str):
                        raise ValueError("فقط شناسه موتور مجاز است؛ فرمان یا مسیر پذیرفته نمی‌شود.")
                    self._json(200, engines.probe(payload["engine_id"]))
                except (ValueError, OSError) as error:
                    self._error(400, str(error))
                return
            if is_plan or build:
                from .plan_service import MAX_BODY, PlanError

                if length > MAX_BODY:
                    self._error(413, "حداکثر اندازه Brief برابر ۶۵۵۳۶ بایت است.")
                    return
                if self.headers.get_all("Content-Type") != ["application/json"]:
                    self._error(415, "بدنه باید JSON باشد.")
                    return
                try:
                    data = self.rfile.read(length)
                    if len(data) != length:
                        raise ValueError
                    payload = json.loads(data)
                    if self.path == "/plan/design":
                        if not isinstance(payload, dict):
                            raise ValueError
                        if payload.get("action") == "dimensions":
                            self._json(200, sites.create_dimensions(payload))
                        else:
                            self._json(200, sites.action(payload))
                    elif build:
                        if not isinstance(payload, dict) or set(payload) != {"option"}:
                            raise PlanError(400, "فقط شماره گزینه پذیرفته‌شده مجاز است.")
                        self._json(
                            202, cad.submit(plans, build.group(1), payload["option"])
                        )
                    else:
                        self._json(202, plans.submit(payload))
                except PlanError as error:
                    self._error(error.status, str(error))
                except (ValueError, UnicodeError, RecursionError, OSError):
                    self._error(400, "مشخصات Brief معتبر نیست.")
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
            if is_site:
                from .plan_service import PlanError

                try:
                    self._json(200, sites.upload(data, filename))
                except PlanError as error:
                    self._error(error.status, str(error))
                except (ValueError, UnicodeError, RecursionError, OSError) as error:
                    self._error(400, str(error)[:500] or "مرز زمین قابل خواندن نیست.")
                return
            try:
                if self.path == "/crosscheck":
                    values = []
                    for name in (
                        "X-Association-Tolerance",
                        "X-Measurement-Tolerance",
                        "X-Input-SHA256",
                    ):
                        header = self.headers.get_all(name, [])
                        if len(header) != 1 or len(header[0]) > 64:
                            raise ValueError
                        values.append(header[0])
                    association, measurement, digest = values
                    if not fullmatch("[0-9a-f]{64}", digest):
                        raise ValueError
                    outputs = build_crosscheck_outputs(
                        data,
                        filename,
                        association_tolerance=float(association),
                        measurement_tolerance=float(measurement),
                        expected_sha256=digest,
                    )
                else:
                    outputs = build_dxf_outputs(data, filename)
            except ValueError:
                message = (
                    "فایل باید با تحلیل فعلی یکسان و تلرانس‌ها متناهی و نامنفی باشند."
                    if self.path == "/crosscheck"
                    else "نام فایل یا محتوای DXF معتبر نیست."
                )
                self._error(400, message)
                return
            self._json(
                200,
                {name: content.decode("utf-8") for name, content in outputs.items()},
            )

    class LocalServer(ThreadingHTTPServer):
        daemon_threads = True

        def server_close(self):
            if cad:
                cad.close()
            if plans:
                plans.close()
            super().server_close()

    server = LocalServer(("127.0.0.1", port), Handler)
    server.plan_service = plans
    server.cad_service = cad
    return server


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument(
        "--plan-studio",
        action="store_true",
        help="Enable the bounded local plan page at /plan/",
    )
    parser.add_argument(
        "--autocad",
        action="store_true",
        help="Allow explicit user-requested AutoCAD rebuilds (Windows only)",
    )
    parser.add_argument(
        "--cad-output",
        type=Path,
        default=Path.home() / "Documents" / "BuildingAIStudio" / "cad",
        help="Persistent CAD output directory owned by this Studio",
    )
    parser.add_argument("--engine-result", type=Path, help="Explicit validated research proposal directory; view only")
    parser.add_argument("--engine-output", type=Path, help="Opt-in persistent fixed engine probes")
    parser.add_argument("--engine-config", type=Path, help="Operator-only IFC Python mapping")
    args = parser.parse_args()
    if args.engine_result and not args.plan_studio:
        parser.error("--engine-result requires --plan-studio")
    if args.autocad and not args.plan_studio:
        parser.error("--autocad requires --plan-studio")

    def stop(signum, frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, stop)
    with create_server(
        args.port,
        plan_studio=args.plan_studio,
        engine_result=args.engine_result,
        engine_output=args.engine_output, engine_config=args.engine_config,
        cad_output=args.cad_output if args.autocad else None,
    ) as server:
        suffix = "/plan/" if args.plan_studio else ""
        print(f"http://127.0.0.1:{server.server_port}{suffix}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
