"""What the window shows and what its controls do, as plain Python with no Tkinter."""

import math
from collections.abc import Callable
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from habit_tracker.domain import HabitError, ReportLine, Tracker
from habit_tracker.report_text import progress_text, streak_text
from habit_tracker.storage import Storage


@dataclass(frozen=True)
class Row:
    """One Habit's line in the window's Daily Report."""

    name: str
    done: bool
    measured: bool
    progress: str
    streak: str

    @property
    def has_checkbox(self) -> bool:
        """Whether the row is ticked by a checkbox; measured rows get an amount box instead."""
        return not self.measured


class TodayView:
    """Today's Daily Report for the window, re-read on every refresh()."""

    def __init__(self, db_path: Path, clock: Callable[[], datetime] = datetime.now):
        self._db_path = Path(db_path)
        self._clock = clock
        self.heading = ""
        self.due: list[Row] = []
        self.not_due: list[Row] = []
        self.status = ""
        self.status_is_error = False
        self.refresh()

    @property
    def is_empty(self) -> bool:
        """Whether there are no Habits to show at all."""
        return not self.due and not self.not_due

    def refresh(self) -> None:
        """Re-read today's Daily Report, taking today from the clock."""
        today = self._clock().date()
        with closing(Storage(self._db_path)) as storage:
            report = Tracker(storage).daily_report(today, today)
        self.heading = f"Today: {today:%A} {today.day} {today:%b %Y}"
        self.due = [_row(line) for line in report.due]
        self.not_due = [_row(line) for line in report.not_due]

    def set_status(self, message: str, *, error: bool = False) -> None:
        """Show a message in the status line, replacing the previous one."""
        self.status = message
        self.status_is_error = error

    def check_in(self, name: str) -> None:
        """Record a Check-in for today (the checkbox being ticked)."""
        self._act(lambda tracker, now: tracker.check_in(name, now.date(), now.date()))

    def uncheck(self, name: str) -> None:
        """Remove today's Check-in (the checkbox being unticked)."""
        self._act(lambda tracker, now: tracker.uncheck(name, now.date()))

    def log(self, name: str, amount_text: str) -> None:
        """Record an Entry of the typed amount for today, at the current time."""

        def record(tracker: Tracker, now: datetime) -> str:
            amount = _amount(amount_text)
            entry = tracker.record_entry(name, amount, now.date(), now.time(), now.date())
            return f"{entry.message} Undo in the terminal: habit unlog {entry.entry_id}"

        self._act(record)

    def _act(self, action: Callable[[Tracker, datetime], str]) -> None:
        """Run one user action: show its message (or its HabitError in red), then refresh.

        Actions such as check_in, uncheck, log and add_habit are built on this:
        `action` gets a Tracker on the database and the clock's current time,
        and returns the message to show.
        """
        try:
            with closing(Storage(self._db_path)) as storage:
                message = action(Tracker(storage), self._clock())
        except HabitError as error:
            self.set_status(str(error), error=True)
        else:
            self.set_status(message)
        self.refresh()


def _amount(text: str) -> float:
    """The typed amount as a number; text that isn't one becomes NaN, which the Tracker refuses."""
    try:
        return float(text)
    except ValueError:
        return math.nan


def _row(line: ReportLine) -> Row:
    return Row(
        name=line.name,
        done=line.done,
        measured=line.unit is not None,
        progress=progress_text(line),
        streak=streak_text(line),
    )