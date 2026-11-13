"""Run the portable studio from a visible Windows console."""

import argparse
import sys
import webbrowser
from threading import Thread

from gateway.dxf_web_app import create_server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        server = create_server(0)
    except OSError:
        print("راه‌اندازی استودیو ممکن نشد. اتصال محلی ویندوز را بررسی کنید.", flush=True)
        return 1

    with server:
        url = f"http://127.0.0.1:{server.server_port}/studio"
        print(url, flush=True)
        print("برای توقف استودیو Enter بزنید یا این پنجره را ببندید.", flush=True)

        def stop_on_enter():
            if sys.stdin.readline():
                server.shutdown()

        Thread(target=stop_on_enter, daemon=True).start()
        if not args.no_browser:
            Thread(target=webbrowser.open, args=(url,), daemon=True).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
