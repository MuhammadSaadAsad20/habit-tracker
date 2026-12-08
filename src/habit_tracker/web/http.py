"""The small pieces every API route uses: Request, Reply, Context and a Routes table.

A route module declares its own table and handlers:

    routes = Routes()

    @routes.post("/api/habits/<habit_id>/archive")
    def archive(request: Request, context: Context):
        with context.open() as session:
            habit = session.habit_at(request.params["habit_id"])
            return {"message": session.tracker.archive(habit.name, context.today())}

A handler returns a JSON-able payload (sent with 200) or a `Reply` for another
status. A `HabitError` it raises becomes 400 `{"error": message}`; `NotFound`
becomes 404.
"""

import re
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs

from habit_tracker.domain import HabitError, Tracker
from habit_tracker.storage import Habit, Storage


class NotFound(Exception):
    """No such route or thing: answered with 404."""


class Refused(Exception):
    """A request the server won't take (cross-site, foreign host, bad body): answered with `status`."""

    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


@dataclass
class Request:
    method: str
    path: str
    query: dict[str, str] = field(default_factory=dict)
    body: Any = None
    params: dict[str, str] = field(default_factory=dict)  # Filled from the route's <placeholders>.
    headers: dict[str, str] = field(default_factory=dict)  # Lower-case names, such as "origin".

    @classmethod
    def from_environ(cls, environ) -> "Request":
        """The request line and headers; the body is read later, only for API writes (see `read_body`)."""
        query = {key: values[-1] for key, values in parse_qs(environ.get("QUERY_STRING", "")).items()}
        path = environ.get("PATH_INFO", "/")
        # wsgiref hands PATH_INFO over as latin-1 decoded bytes; get the UTF-8 text back.
        path = path.encode("latin-1").decode("utf-8", "replace")
        headers = {key[5:].lower().replace("_", "-"): value
                   for key, value in environ.items() if key.startswith("HTTP_")}
        for key in ("CONTENT_TYPE", "CONTENT_LENGTH"):
            if environ.get(key):
                headers[key.lower().replace("_", "-")] = environ[key]
        return cls(environ.get("REQUEST_METHOD", "GET").upper(), path, query, None, {}, headers)

    @property
    def is_write(self) -> bool:
        return self.method != "GET"  # The app answers HEAD as GET before this is asked.


@dataclass
class Reply:
    status: int
    payload: Any


@dataclass
class Session:
    """One request's open database: the Storage and a Tracker on it."""

    storage: Storage
    tracker: Tracker

    def habit_id(self, name: str) -> int:
        """The id of the Habit named `name` (any case); an unknown name gets the domain's message."""
        return self.storage.find_habit(self.tracker.habit_name(name)).id

    def habit_sent(self, habit_id) -> Habit:
        """The Habit a body's or query's `habit_id` names: refused (400) when none is sent,
        NotFound (404) when there is no such Habit."""
        if habit_id is None:
            raise HabitError("Say which Habit: send its habit_id.")
        return self.habit_at(habit_id)

    def habit_at(self, habit_id) -> Habit:
        """The Habit a URL's `<habit_id>` (or a sent id) names; NotFound (a 404) when there is none."""
        number = parse_id(habit_id)
        habit = self.storage.habit_by_id(number) if number is not None else None
        if habit is None:
            raise NotFound("No such Habit.")
        return habit


class Context:
    """What every handler shares: the database path and the clock."""

    def __init__(self, db_path: Path, clock: Callable[[], datetime]):
        self.db_path = db_path
        self.clock = clock

    def now(self) -> datetime:
        return self.clock()

    def today(self) -> date:
        return self.clock().date()

    def day(self, text) -> date:
        """The Day a request names as YYYY-MM-DD (in its query or body), or today when it names none."""
        return parse_day(text) if text else self.today()

    @contextmanager
    def open(self) -> Iterator[Session]:
        """Open the database for one request, closing it again afterwards."""
        with closing(Storage(self.db_path)) as storage:
            yield Session(storage, Tracker(storage))


MAX_ID = 2**63 - 1
"""SQLite's largest integer: a bigger id can't name anything stored."""


def parse_id(text) -> int | None:
    """The id a URL segment or body field names, or None when it can't name a stored row:
    only ASCII digits (not "١" or "１"), only up to MAX_ID. A JSON int is taken as is."""
    if isinstance(text, bool):
        return None
    if isinstance(text, int):
        number = text
    elif isinstance(text, str) and re.fullmatch(r"[0-9]+", text):
        number = int(text)
    else:
        return None
    return number if 0 < number <= MAX_ID else None


def parse_day(text) -> date:
    """A YYYY-MM-DD Day, refused with the CLI's wording otherwise."""
    try:
        return date.fromisoformat(str(text))
    except ValueError:
        raise HabitError(f"{text!r} is not a date; use YYYY-MM-DD.") from None


Handler = Callable[[Request, Context], Any]


@dataclass
class Route:
    method: str
    pattern: re.Pattern
    handler: Handler


class Routes:
    """One feature's routes. Paths may hold `<name>` placeholders matching one path segment."""

    def __init__(self):
        self.routes: list[Route] = []

    def _add(self, method: str, path: str, handler: Handler) -> None:
        regex = re.sub(r"<(\w+)>", r"(?P<\1>[^/]+)", path)
        self.routes.append(Route(method, re.compile(f"^{regex}$"), handler))

    def _decorator(self, method: str, path: str):
        def register(handler: Handler) -> Handler:
            self._add(method, path, handler)
            return handler

        return register

    def get(self, path: str):
        return self._decorator("GET", path)

    def post(self, path: str):
        return self._decorator("POST", path)

    def patch(self, path: str):
        return self._decorator("PATCH", path)

    def delete(self, path: str):
        return self._decorator("DELETE", path)

    def matching(self, path: str) -> Iterator[tuple[Route, dict[str, str]]]:
        """Every route whose path matches, with its placeholders filled in."""
        for route in self.routes:
            found = route.pattern.match(path)
            if found:
                yield route, found.groupdict()
