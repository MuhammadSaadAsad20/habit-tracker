"""Start the web app: `habit-web`, or `python -m habit_tracker.web` when Scripts isn't on PATH.

Serves the app on this PC with the standard library's WSGI server, on the same
database as the `habit` command, and prints where to open it on this PC and on
a phone on the same Wi-Fi.
"""

import argparse
import socket
import socketserver
from collections.abc import Callable
from wsgiref.simple_server import WSGIRequestHandler, WSGIServer, make_server

from habit_tracker.storage import default_db_path
from habit_tracker.web.api import LOCAL_HOSTS, make_app

DEFAULT_PORT = 8765


class _ThreadingServer(socketserver.ThreadingMixIn, WSGIServer):
    """Answers the phone and the PC at the same time."""

    daemon_threads = True


class _QuietHandler(WSGIRequestHandler):
    """No line printed per request."""

    def log_message(self, format, *args):
        pass


def serve_forever(app, host: str, port: int) -> None:
    """Serve `app` until Ctrl+C."""
    with make_server(host, port, app, server_class=_ThreadingServer, handler_class=_QuietHandler) as server:
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")


def find_wifi_address() -> str | None:
    """This PC's address on its local network, or None if it has none.

    Connecting a UDP socket sends nothing; it only makes the system pick the
    interface it would route through.
    """
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.connect(("10.255.255.255", 1))
            address = probe.getsockname()[0]
    except OSError:
        return None
    return None if address.startswith("127.") or address == "0.0.0.0" else address


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="habit-web", description="Serve the habit tracker web app on this PC.")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help=f"port to listen on (default {DEFAULT_PORT})")
    parser.add_argument("--local", action="store_true", help="only allow this PC, not phones on the Wi-Fi")
    return parser


def main(
    argv=None,
    *,
    serve: Callable = serve_forever,
    wifi_address: Callable[[], str | None] = find_wifi_address,
) -> int:
    args = _parser().parse_args(argv)
    host = "127.0.0.1" if args.local else "0.0.0.0"
    address = None if args.local else wifi_address()
    app = make_app(default_db_path(), hosts=LOCAL_HOSTS + ((address,) if address else ()))
    print("Habit tracker web app")
    print(f"  On this PC:  http://localhost:{args.port}")
    if not args.local:
        if address:
            print(f"  On your phone (same Wi-Fi):  http://{address}:{args.port}")
        else:
            print("  (couldn't find this PC's Wi-Fi address, so there's no phone address to show)")
        print("Warning: there is no login. Anyone on the same Wi-Fi can use it; use --local to allow only this PC.")
    print("Press Ctrl+C to stop.")
    serve(app, host, args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
