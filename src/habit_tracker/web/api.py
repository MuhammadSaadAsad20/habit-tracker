"""The web app as a WSGI app: a JSON API over the Tracker, plus the static page.

`make_app(db_path, clock)` builds it. API routes live in `habit_tracker.web.routes`,
one module per feature, each with its own `routes = Routes()` table; this module
only dispatches to them, turns a `HabitError` into a 400 `{"error": message}`
(plus `"archived_habit_id": id` when a record was refused because that Habit is Archived)
and serves the files under `static/` (listed once at start-up) for every other GET.

It also guards the door: it answers only its own host names, takes API writes only
as same-origin JSON of at most 16 KB, answers HEAD as GET without a body, and adds
the security headers to every response.
"""

import json
import mimetypes
from collections.abc import Callable
from datetime import datetime
from importlib import resources
from pathlib import Path

from habit_tracker.domain import ArchivedHabitError, HabitError
from habit_tracker.web.http import Context, NotFound, Refused, Reply, Request
from habit_tracker.web.routes import ROUTE_TABLES
from habit_tracker.web.wording import field_of, for_the_app

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".webmanifest": "application/manifest+json",
    ".json": "application/json",
    ".woff2": "font/woff2",
}

STATUS_TEXT = {200: "200 OK", 201: "201 Created", 400: "400 Bad Request", 403: "403 Forbidden",
               404: "404 Not Found", 405: "405 Method Not Allowed", 413: "413 Content Too Large"}


LOCAL_HOSTS = ("localhost", "127.0.0.1", "[::1]")
MAX_BODY = 16 * 1024
SECURITY_HEADERS = [
    ("X-Content-Type-Options", "nosniff"),
    ("Referrer-Policy", "no-referrer"),
    ("Content-Security-Policy",
     "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; frame-ancestors 'none'"),
]


def make_app(db_path: Path, clock: Callable[[], datetime] = datetime.now, *, hosts=LOCAL_HOSTS):
    """The WSGI app on the database at `db_path`, taking "now" from `clock`.

    It answers only requests addressed (in `Host`) to one of `hosts` at the port it
    listens on, so a web page can't reach it through a DNS-rebinding trick.
    """
    context = Context(Path(db_path), clock)
    static = _static_files(resources.files("habit_tracker.web") / "static")
    hosts = frozenset(host.lower() for host in hosts)

    def app(environ, start_response):
        request = Request.from_environ(environ)
        head = request.method == "HEAD"
        if head:  # Answered as GET, without the body.
            request.method = "GET"
        if request.path.startswith("/api/"):
            status, headers, body = _api(request, context, environ, hosts)
        elif not _addressed_to(request, environ, hosts):
            status, headers, body = 403, [("Content-Type", "text/plain; charset=utf-8")], b"Unknown host"
        else:
            status, headers, body = _static(request, static)
        headers += SECURITY_HEADERS + [("Content-Length", str(len(body)))]
        start_response(STATUS_TEXT.get(status, f"{status} Unknown"), headers)
        return [b"" if head else body]

    return app


def _addressed_to(request: Request, environ, hosts: frozenset) -> bool:
    """Whether the request's `Host` names one of `hosts`, at the port the server listens on."""
    host = request.headers.get("host", "").lower()
    if host.startswith("["):  # An IPv6 literal such as [::1]:8765.
        name, _, rest = host.partition("]")
        name, port = name + "]", rest.removeprefix(":")
    else:
        name, _, port = host.partition(":")
    return name in hosts and (port or "80") == str(environ.get("SERVER_PORT", "80"))


def _api(request: Request, context: Context, environ, hosts) -> tuple[int, list[tuple[str, str]], bytes]:
    try:
        if not _addressed_to(request, environ, hosts):
            raise Refused(403, "This server only answers to its own address.")
        if request.is_write:
            _refuse_cross_site(request, environ)
            request.body = _read_body(environ)
        else:
            request.body = {}
        reply = _dispatch(request, context)
    except Refused as refused:
        reply = Reply(refused.status, {"error": str(refused)})
    except HabitError as error:
        reply = Reply(400, {"error": for_the_app(str(error))})
        field = field_of(reply.payload["error"])
        if field:  # The Add / Edit dialog shows it under that field.
            reply.payload["field"] = field
        if isinstance(error, ArchivedHabitError):  # The app's error toast offers Restore, by id.
            with context.open() as session:
                reply.payload["archived_habit_id"] = session.habit_id(error.habit_name)
    except NotFound as missing:
        reply = Reply(404, {"error": str(missing) or "Not found."})
    if isinstance(reply.payload, dict) and isinstance(reply.payload.get("message"), str):
        reply.payload["message"] = for_the_app(reply.payload["message"])
    body = json.dumps(reply.payload, ensure_ascii=False).encode("utf-8")
    headers = [("Content-Type", "application/json; charset=utf-8"), ("Cache-Control", "no-store")]
    return reply.status, headers, body


def _refuse_cross_site(request: Request, environ) -> None:
    """Writes must be JSON (so a browser asks before sending one cross-site) and come from this app's own page."""
    content_type = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if content_type != "application/json":
        raise Refused(403, "Changes must be sent as JSON.")
    origin = request.headers.get("origin")
    own_origin = f"{environ.get('wsgi.url_scheme', 'http')}://{request.headers.get('host', '')}"
    if origin is not None and origin != own_origin:
        raise Refused(403, "Changes are only accepted from this app's own page.")
    if request.headers.get("sec-fetch-site", "same-origin") not in ("same-origin", "none"):
        raise Refused(403, "Changes are only accepted from this app's own page.")


def _read_body(environ):
    """The JSON object an API write sends (empty without a body); at most MAX_BODY bytes are ever read."""
    length_text = (environ.get("CONTENT_LENGTH") or "0").strip()
    if not length_text.isdecimal():
        raise Refused(400, "The request's Content-Length isn't a number.")
    length = int(length_text)
    if length > MAX_BODY:
        raise Refused(413, "That request is too large.")
    raw = environ["wsgi.input"].read(length) if length else b""
    try:
        body = json.loads(raw) if raw else {}
    except ValueError:
        raise HabitError("The request body isn't valid JSON.") from None
    if not isinstance(body, dict):  # Every write takes named fields, so handlers can rely on a dict.
        raise Refused(400, "The request body must be a JSON object.")
    return body


def _dispatch(request: Request, context: Context) -> Reply:
    """Run the route matching the request's method and path."""
    path_matched = False
    for table in ROUTE_TABLES:
        for route, params in table.matching(request.path):
            path_matched = True
            if route.method == request.method:
                request.params = params
                result = route.handler(request, context)
                return result if isinstance(result, Reply) else Reply(200, result)
    if path_matched:
        return Reply(405, {"error": f"{request.method} isn't allowed here."})
    raise NotFound()


def _static_files(folder, prefix: str = "/") -> dict:
    """Every file under `folder`, keyed by its URL path, with its content type: the only files ever served."""
    files = {}
    if not folder.is_dir():  # The published site's zip has no static files: the browser has the page.
        return files
    for entry in folder.iterdir():
        if entry.is_dir():
            files.update(_static_files(entry, f"{prefix}{entry.name}/"))
        elif entry.is_file():
            suffix = Path(entry.name).suffix
            content_type = (CONTENT_TYPES.get(suffix) or mimetypes.guess_type(entry.name)[0]
                            or "application/octet-stream")
            files[prefix + entry.name] = (entry, content_type)
    return files


def _static(request: Request, files: dict) -> tuple[int, list[tuple[str, str]], bytes]:
    found = files.get("/index.html" if request.path == "/" else request.path)
    if request.method != "GET" or found is None:
        return _not_found()
    file, content_type = found
    return 200, [("Content-Type", content_type), ("Cache-Control", "no-cache")], file.read_bytes()


def _not_found() -> tuple[int, list[tuple[str, str]], bytes]:
    return 404, [("Content-Type", "text/plain; charset=utf-8")], b"Not found"
