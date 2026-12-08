"""Calling the web app's WSGI app directly: no sockets, a fixed clock, a temporary database.

Web test modules import the fixtures they use:

    from web_helpers import cli, clock, db_path, web  # noqa: F401  (pytest fixtures)

`web.get("/api/report")` returns a Response with `.status` (an int), `.headers`
(lower-cased names), `.body` (bytes), `.text` and `.json`. `web.post`,
`web.patch` and `web.delete` take an optional `json=` body. `web.request` also takes
`headers=` (CGI-style names such as `HTTP_ORIGIN` or `CONTENT_TYPE`, overriding the
defaults) and a raw `body=`. Requests come addressed to `Host: localhost`, and
writes carry `Content-Type: application/json`, as the page's own requests do. Move time with
`clock.now = datetime(...)`; `cli("checkin Read")` runs a `habit` command
against the same database at the clock's time. `habit_id(web, "Read")` is the id
a check-in or Entry names its Habit by.
"""

import io
import json as jsonlib
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import unquote, urlsplit

import pytest

from cli_helpers import run
from habit_tracker.web.api import make_app

MONDAY = datetime(2027, 1, 4, 9, 0)


class Clock:
    """A clock the test can move."""

    def __init__(self, now: datetime):
        self.now = now

    def __call__(self) -> datetime:
        return self.now


@dataclass
class Response:
    status: int
    headers: dict[str, str]
    body: bytes

    @property
    def json(self):
        return jsonlib.loads(self.body)

    @property
    def text(self) -> str:
        return self.body.decode("utf-8")


class WebClient:
    """Sends requests straight to a WSGI app and collects what it answers."""

    def __init__(self, app):
        self.app = app

    def request(self, method: str, url: str, json=None, headers=None, body: bytes | None = None) -> Response:
        parts = urlsplit(url)
        if body is None:
            body = b"" if json is None else jsonlib.dumps(json).encode("utf-8")
        is_write = method not in ("GET", "HEAD")
        environ = {
            "REQUEST_METHOD": method,
            # As wsgiref does: percent-decoded, UTF-8 bytes seen as latin-1 text.
            "PATH_INFO": unquote(parts.path).encode("utf-8").decode("latin-1"),
            "QUERY_STRING": parts.query,
            "CONTENT_TYPE": "application/json" if json is not None or is_write else "",
            "CONTENT_LENGTH": str(len(body)),
            "wsgi.input": io.BytesIO(body),
            "SERVER_NAME": "localhost",
            "SERVER_PORT": "80",
            "HTTP_HOST": "localhost",
            "wsgi.url_scheme": "http",
            **(headers or {}),
        }
        started = {}

        def start_response(status, headers, exc_info=None):
            started["status"] = int(status.split()[0])
            started["headers"] = {name.lower(): value for name, value in headers}

        chunks = self.app(environ, start_response)
        try:
            data = b"".join(chunks)
        finally:
            if hasattr(chunks, "close"):
                chunks.close()
        return Response(started["status"], started["headers"], data)

    def get(self, url: str) -> Response:
        return self.request("GET", url)

    def post(self, url: str, json=None) -> Response:
        return self.request("POST", url, {} if json is None else json)

    def patch(self, url: str, json=None) -> Response:
        return self.request("PATCH", url, {} if json is None else json)

    def delete(self, url: str, json=None) -> Response:
        return self.request("DELETE", url, json)


def habit_id(web: WebClient, name: str) -> int:
    """The id GET /api/habits lists for the Habit named `name` (an Archived one too)."""
    habits = web.get("/api/habits").json
    return next(row["id"] for row in habits["active"] + habits["archived"] if row["name"] == name)


@pytest.fixture
def clock():
    return Clock(MONDAY)


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "habits.db"


@pytest.fixture
def web(db_path, clock):
    """A client for the web app on a temporary database, at the clock's time."""
    return WebClient(make_app(db_path, clock))


@pytest.fixture
def cli(tmp_path, capsys, clock):
    """Run a `habit` command against the web app's database, at the clock's time."""

    def run_command(command):
        code, out, err = run(tmp_path, capsys, command, now=clock.now)
        assert code == 0, err
        return out

    return run_command
