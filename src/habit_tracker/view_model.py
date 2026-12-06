"""What the window shows and what its controls do, as plain Python with no Tkinter."""

import math
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from habit_tracker.domain import HabitError, ReportLine, Tracker
from habit_tracker.report_text import progress_text, streak_text
from habit_tracker.schedule import ScheduleChoice, chosen_schedule
from habit_tracker.storage import Storage


@dataclass(frozen=True)
class Row:
    """One Habit's line in the window's Daily Report.

    A measured row gets an amount box (holding `typed_amount`) instead of a checkbox.
    """

    name: str
    done: bool
    measured: bool
    progress: str
    streak: str
    typed_amount: str = ""


@dataclass(frozen=True)
class AddForm:
    """The add form's fields as entered: text boxes as text, weekdays as 0 (Mon) to 6 (Sun)."""

    name: str = ""
    schedule: ScheduleChoice = ScheduleChoice.EVERY_DAY
    weekdays: frozenset[int] = frozenset()
    weekly_target: str = ""
    unit: str = ""
    daily_goal: str = ""

    @property
    def shows_weekdays(self) -> bool:
        """Whether the weekday checkboxes are shown (only for On these weekdays)."""
        return self.schedule is ScheduleChoice.ON_THESE_WEEKDAYS

    @property
    def shows_weekly_target(self) -> bool:
        """Whether the Weekly target box is shown (only for N days a week)."""
        return self.schedule is ScheduleChoice.WEEKLY_TARGET

    @property
    def goal_enabled(self) -> bool:
        """Whether the Daily goal box can be typed in: only once there is a Unit."""
        return bool(self.unit.strip())

    @property
    def daily_goal_box(self) -> str:
        """What the Daily goal box holds: what was typed, or nothing once the Unit is cleared."""
        return self.daily_goal if self.goal_enabled else ""


class TodayView:
    """Today's Daily Report for the window, re-read on every refresh()."""

    def __init__(self, db_path: Path, clock: Callable[[], datetime] = datetime.now):
        self._db_path = Path(db_path)
        self._clock = clock
        self._refused_amount: tuple[str, str] | None = None
        self.heading = ""
        self.due: list[Row] = []
        self.not_due: list[Row] = []
        self.status = ""
        self.status_is_error = False
        self.refresh()
        self.add_form_open = self.is_empty

    @property
    def is_empty(self) -> bool:
        """Whether there are no Habits to show at all."""
        return not self.due and not self.not_due

    def refresh(self) -> bool:
        """Re-read today's Daily Report, taking today from the clock; return whether it changed.

        When the last Habit has gone, the add form opens again.
        """
        before = (self.heading, self.due, self.not_due)
        was_empty = self.is_empty
        today = self._clock().date()
        with self._tracker() as tracker:
            report = tracker.daily_report(today, today)
        self.heading = f"Today: {today:%A} {today.day} {today:%b %Y}"
        self.due = [self._row(line) for line in report.due]
        self.not_due = [self._row(line) for line in report.not_due]
        if self.is_empty and not was_empty:
            self.add_form_open = True
        return (self.heading, self.due, self.not_due) != before

    def set_status(self, message: str, *, error: bool = False) -> None:
        """Show a message in the status line, replacing the previous one."""
        self.status = message
        self.status_is_error = error

    def toggle_add_form(self) -> None:
        """The "Add habit" button: open the add form, or close it if open."""
        self.add_form_open = not self.add_form_open

    def add_habit(self, form: AddForm) -> bool:
        """Add a Habit from the add form; return whether it was added (which closes the form)."""

        def add(tracker: Tracker, now: datetime) -> str:
            target = _weekly_target(form.weekly_target) if form.shows_weekly_target else None
            weekdays, target = chosen_schedule(form.schedule, set(form.weekdays), target)
            unit = form.unit.strip() or None
            goal = _daily_goal(form.daily_goal) if unit else None
            return tracker.add_habit(form.name, now.date(), weekdays, unit, goal, target)

        self._act(add)
        if self.status_is_error:
            return False
        self.add_form_open = False
        return True

    def check_in(self, name: str) -> None:
        """Record a Check-in for today (the checkbox being checked)."""
        self._act(lambda tracker, now: tracker.check_in(name, now.date(), now.date()))

    def uncheck(self, name: str) -> None:
        """Remove today's Check-in (the checkbox being cleared)."""
        self._act(lambda tracker, now: tracker.uncheck(name, now.date()))

    def record_entry(self, name: str, amount_text: str) -> None:
        """Record an Entry of the typed amount for today; a refused amount stays in its row."""

        def record(tracker: Tracker, now: datetime) -> str:
            amount = _amount(amount_text)
            entry = tracker.record_entry(name, amount, now.date(), now.time(), now.date())
            return f"{entry.message} Undo in the terminal: habit unlog {entry.entry_id}"

        self._act(record, refused_amount=(name, amount_text))

    def _act(
        self, action: Callable[[Tracker, datetime], str], refused_amount: tuple[str, str] | None = None
    ) -> None:
        """Run one user action: show its message (or its HabitError in red), then refresh.

        `action` gets a Tracker on the database and the clock's current time, and
        returns the message to show. If it is refused, `refused_amount` (a row's
        name and typed text) is kept in that row's amount box.
        """
        self._refused_amount = None
        try:
            with self._tracker() as tracker:
                message = action(tracker, self._clock())
        except HabitError as error:
            self.set_status(str(error), error=True)
            self._refused_amount = refused_amount
        else:
            self.set_status(message)
        self.refresh()

    @contextmanager
    def _tracker(self) -> Iterator[Tracker]:
        """A Tracker on the database, closed again afterwards."""
        with closing(Storage(self._db_path)) as storage:
            yield Tracker(storage)

    def _row(self, line: ReportLine) -> Row:
        refused_name, typed = self._refused_amount or (None, "")
        return Row(
            name=line.name,
            done=line.done,
            measured=line.unit is not None,
            progress=progress_text(line),
            streak=streak_text(line),
            typed_amount=typed if line.name == refused_name else "",
        )


def _weekly_target(text: str) -> int:
    """The Weekly target box as a number; text that isn't one gets the domain's range message."""
    try:
        return int(text)
    except ValueError:
        raise HabitError("A Weekly target must be between 1 and 7.") from None


def _daily_goal(text: str) -> float | None:
    """The Daily goal box as a number, or None when blank; text that isn't one gets the goal message."""
    if not text.strip():
        return None
    try:
        return float(text)
    except ValueError:
        raise HabitError("A Daily goal must be a number greater than zero.") from None


def _amount(text: str) -> float:
    """The typed amount as a number; text that isn't one becomes NaN, which the Tracker refuses."""
    try:
        return float(text)
    except ValueError:
        return math.nan
