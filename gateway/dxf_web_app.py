"""Serve the local DXF inspection window on IPv4 loopback."""

import argparse
import json
import secrets
import signal
from hmac import compare_digest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from re import fullmatch

from building_ai.drawing.universal_input import catalog, inspect_input

from .dwg_adapter import converter, read_dwg
from .dxf_crosscheck_job import build_crosscheck_outputs
from .dxf_file_job import MAX_INPUT_BYTES, build_dxf_outputs

_FRONTEND = Path(__file__).resolve().parents[1] / "frontend"
_ASSETS = {
    "/": ("index.html", "text/html"),
    "/app.js": ("app.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
}


def create_server(port: int, *, plan_studio: bool = False, project_store=None) -> ThreadingHTTPServer:
    """Create a loopback-only server with a token unique to this instance."""
    token = secrets.token_urlsafe(32)
    plans = None
    assets = dict(_ASSETS)
    if plan_studio:
        from .plan_service import PlanService

        plans = PlanService(project_store=project_store)
        assets.update(
            {
                "/plan/": ("plan.html", "text/html"),
                "/plan/app.js": ("plan.js", "text/javascript"),
                "/plan/style.css": ("plan.css", "text/css"),
                "/plan/study-history.js": ("study-history.js", "text/javascript"),
                "/plan/spatial-view.js": ("spatial-view.js", "text/javascript"),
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
            # Ignore query metadata only on known static page paths.
            asset_path = self.path.split("?", 1)[0]
            if asset_path not in {"/", "/plan/"}:
                asset_path = self.path
            if plans and self.path.startswith("/plan/") and asset_path not in assets:
                from .plan_service import JOB_ROUTE, PlanError, default_brief

                try:
                    if self.path == "/plan/assistant/status":
                        from .architect_assistant import status

                        self._json(200, status())
                    elif self.path == "/plan/learned/status":
                        from building_ai.providers.text2floorplan import status

                        self._json(200, status())
                    elif self.path == "/plan/resplan/status":
                        from building_ai.design.resplan_reference import load_index

                        try:
                            cases, digest = load_index()
                        except ValueError:
                            self._json(200, {"status": "NOT_CONFIGURED"})
                        else:
                            self._json(200, {"status": "CONFIGURED", "indexed_cases": len(cases),
                                             "index_sha256": digest})
                    elif match := fullmatch(r"/plan/learned/([0-9a-f]{32})(?:/files/([a-zA-Z0-9_.-]+))?", self.path):
                        from .learned_study import learned_file, learned_state

                        if match[2]:
                            body, media = learned_file(plans, match[1], match[2])
                            self._send(200, body, media)
                        else:
                            self._json(200, learned_state(plans, match[1]))
                    elif self.path == "/plan/inputs/catalog":
                        self._json(200, catalog(dwg_available=converter() is not None))
                    elif self.path == "/plan/studies":
                        self._json(200, plans.archive_list())
                    elif match := fullmatch(r"/plan/studies/([0-9a-f]{32})", self.path):
                        self._json(200, plans.archive_read(match[1]))
                    elif self.path == "/plan/brief":
                        self._json(
                            200,
                            {"brief": default_brief(), "interactive_undo": "DEFERRED"},
                        )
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
            elif asset_path in assets:
                filename, media_type = assets[asset_path]
                body = (_FRONTEND / filename).read_bytes()
                if asset_path == "/" and plans:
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
            is_plan = plans is not None and self.path == "/plan/jobs"
            is_learned = plans is not None and self.path == "/plan/learned"
            is_input = plans is not None and self.path == "/plan/inputs"
            is_assistant = plans is not None and self.path == "/plan/assistant"
            is_program = plans is not None and self.path == "/plan/program"
            is_zoning = plans is not None and self.path == "/plan/program/zoning"
            is_child = plans is not None and self.path == "/plan/program/subdivide"
            is_program_assistant = plans is not None and self.path == "/plan/program/assistant"
            is_save = plans is not None and self.path == "/plan/revisions/save"
            is_restore = plans is not None and self.path == "/plan/revisions/restore"
            is_release = plans is not None and self.path == "/plan/revisions/release"
            is_edit = plans is not None and self.path == "/plan/edit/divider"
            is_swap = plans is not None and self.path == "/plan/edit/room-swap"
            is_tool_proposal = plans is not None and self.path == "/plan/assistant/tools/propose"
            is_tool_apply = plans is not None and self.path == "/plan/assistant/tools/apply"
            if self.path not in {"/analyze", "/crosscheck"} and not is_plan and not is_learned and not is_input and not is_assistant and not is_program and not is_zoning and not is_child and not is_program_assistant and not is_save and not is_restore and not is_release and not is_edit and not is_swap and not is_tool_proposal and not is_tool_apply:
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
            if is_plan or is_learned or is_assistant or is_program or is_zoning or is_child or is_program_assistant or is_save or is_restore or is_release or is_edit or is_swap or is_tool_proposal or is_tool_apply:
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
                    if is_learned:
                        from .learned_study import submit_learned

                        self._json(202, submit_learned(plans, payload))
                    elif is_assistant:
                        from .architect_assistant import propose

                        self._json(200, propose(payload))
                    elif is_program_assistant:
                        from .architect_assistant import propose_program

                        self._json(200, propose_program(payload))
                    elif is_program:
                        self._json(200, plans.allocate_program(payload))
                    elif is_zoning:
                        self._json(200, plans.zone_program(payload))
                    elif is_child:
                        self._json(200, plans.subdivide_zone(payload))
                    elif is_save:
                        self._json(201, plans.save_plan(payload))
                    elif is_restore:
                        self._json(200, plans.restore_plan(payload))
                    elif is_release:
                        self._json(200, plans.release_saved_plan(payload))
                    elif is_edit:
                        self._json(200, plans.edit_divider(payload))
                    elif is_swap:
                        self._json(200, plans.edit_room_swap(payload))
                    elif is_tool_proposal:
                        self._json(200, plans.propose_design_tool(payload))
                    elif is_tool_apply:
                        self._json(200, plans.apply_design_tool(payload))
                    else:
                        self._json(202, plans.submit(payload))
                except PlanError as error:
                    self._error(error.status, str(error))
                except (ValueError, UnicodeError, RecursionError, OSError, ArithmeticError):
                    self._error(400, "مشخصات Brief معتبر نیست.")
                return
            if length > MAX_INPUT_BYTES:
                self._error(413, "حداکثر اندازهٔ فایل ۲٬۰۰۰٬۰۰۰ بایت است.")
                return
            if self.headers.get_all("Content-Type") != ["application/octet-stream"]:
                self._error(415, "بدنهٔ درخواست باید بایت‌های فایل باشد.")
                return
            names = self.headers.get_all("X-Input-Filename" if is_input else "X-DXF-Filename", [])
            try:
                if len(names) != 1:
                    raise ValueError
                filename = bytes.fromhex(names[0]).decode("utf-8")
            except ValueError:
                self._error(400, "نام فایل معتبر نیست.")
                return

            try:
                data = self.rfile.read(length)
            except OSError:
                self._error(400, "دریافت فایل کامل نشد.")
                return
            if len(data) != length:
                self._error(400, "دریافت فایل کامل نشد.")
                return
            if is_input:
                from .plan_service import validate

                units = self.headers.get_all("X-Site-Units", [])
                if units and (len(units) != 1 or units[0] not in {"1", "2", "4", "5", "6"}
                              or not filename.lower().endswith((".dwg", ".dxf"))):
                    self._error(400, "واحد انتخاب‌شده معتبر نیست.")
                    return
                try:
                    executable = converter() if filename.lower().endswith(".dwg") else None
                    result = inspect_input(
                        data, filename, dxf_reader=build_dxf_outputs, brief_validator=validate,
                        dwg_reader=(lambda raw: read_dwg(raw, executable)) if executable else None,
                        unit_override=int(units[0]) if units else None,
                    )
                    self._json(200, plans.register_site(result))
                except (ValueError, TypeError, OverflowError, RecursionError):
                    self._error(400, "خواندن فایل DWG ناموفق بود؛ فایل سالم و خواننده محلی را بررسی کنید." if filename.lower().endswith(".dwg") else "نام فایل یا محتوای آن معتبر نیست.")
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
            if plans:
                plans.close()
            super().server_close()

    server = LocalServer(("127.0.0.1", port), Handler)
    server.plan_service = plans
    return server


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument(
        "--plan-studio",
        action="store_true",
        help="Enable the bounded local plan page at /plan/",
    )
    parser.add_argument("--project-store", type=Path, help="Optional local SQLite study history file")
    args = parser.parse_args()
    if args.project_store is not None and not args.plan_studio:
        parser.error("--project-store requires --plan-studio")

    def stop(signum, frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, stop)
    with create_server(args.port, plan_studio=args.plan_studio, project_store=args.project_store) as server:
        suffix = "/plan/" if args.plan_studio else ""
        print(f"http://127.0.0.1:{server.server_port}{suffix}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()

