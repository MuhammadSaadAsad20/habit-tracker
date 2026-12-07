"""The web app as a WSGI app: a JSON API over the Tracker, plus the static page.

`make_app(db_path, clock)` builds it. API routes live in `habit_tracker.web.routes`,
one module per feature, each with its own `routes = Routes()` table; this module
only dispatches to them, turns a `HabitError` into a 400 `{"error": message}`
(plus `"archived_habit": name` when a record was refused because that Habit is Archived)
and serves `static/` for every other GET.
"""

import json
import mimetypes
from collections.abc import Callable
from datetime import datetime
from importlib import resources
from pathlib import Path

from habit_tracker.domain import ArchivedHabitError, HabitError
from habit_tracker.web.http import Context, NotFound, Reply, Request
from habit_tracker.web.routes import ROUTE_TABLES
from habit_tracker.web.wording import for_the_app

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".webmanifest": "application/manifest+json",
    ".json": "application/json",
}

STATUS_TEXT = {200: "200 OK", 201: "201 Created", 400: "400 Bad Request", 404: "404 Not Found",
               405: "405 Method Not Allowed"}


def make_app(db_path: Path, clock: Callable[[], datetime] = datetime.now):
    """The WSGI app on the database at `db_path`, taking "now" from `clock`."""
    context = Context(Path(db_path), clock)
    static = _static_files(resources.files("habit_tracker.web") / "static")

    def app(environ, start_response):
        request = Request.from_environ(environ)
        if request.path.startswith("/api/"):
            status, headers, body = _api(request, context)
        else:
            status, headers, body = _static(request, static)
        start_response(STATUS_TEXT.get(status, f"{status} Unknown"), headers)
        return [body]

    return app


def _api(request: Request, context: Context) -> tuple[int, list[tuple[str, str]], bytes]:
    try:
        reply = _dispatch(request, context)
    except HabitError as error:
        reply = Reply(400, {"error": for_the_app(str(error))})
        if isinstance(error, ArchivedHabitError):  # The app's error toast offers Restore.
            reply.payload["archived_habit"] = error.habit_name
    except NotFound as missing:
        reply = Reply(404, {"error": str(missing) or "Not found."})
    if isinstance(reply.payload, dict) and isinstance(reply.payload.get("message"), str):
        reply.payload["message"] = for_the_app(reply.payload["message"])
    body = json.dumps(reply.payload, ensure_ascii=False).encode("utf-8")
    headers = [("Content-Type", "application/json; charset=utf-8"), ("Cache-Control", "no-store")]
    return reply.status, headers, body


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
