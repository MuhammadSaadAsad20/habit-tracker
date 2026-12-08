"""Habit-tracking rules: what is due on a Day and whether it is Done."""

import math
from dataclasses import dataclass
from datetime import date, time, timedelta
from enum import StrEnum
from typing import NamedTuple

from habit_tracker.storage import ALL_WEEKDAYS, EntryRow, Habit, Settings, Storage


@dataclass
class ReportLine:
    name: str
    done: bool
    streak: int = 0
    streak_in_weeks: bool = False
    unit: str | None = None
    total: float = 0
    daily_goal: float | None = None
    weekly_target: int | None = None
    done_this_week: int = 0


@dataclass
class DailyReport:
    day: date
    due: list[ReportLine]
    not_due: list[ReportLine]


@dataclass(frozen=True)
class RecordedEntry:
    """A newly recorded Entry: its id (for 'habit unlog') and what to tell the user."""

    entry_id: int
    message: str


@dataclass(frozen=True)
class DayEntries:
    """A Habit's Entries on one Day, earliest first."""

    habit_name: str
    unit: str | None
    rows: list[EntryRow]


class Tally(NamedTuple):
    """How many of the last few Days or Weeks counted were hit: Done, or a Weekly target met."""

    hit: int
    out_of: int


class DayStatus(StrEnum):
    """How a Day went, for the heatmaps; the values are what the web API sends.

    For one Habit (`Tracker.day_status`): DONE, PARTIAL (some Entries, short of the Daily goal),
    MISSED, OPEN (today, due and not Done yet), NOT_DUE, ARCHIVED, BEFORE (it was created
    later) or FUTURE. For a whole Day across Habits (the Insights month): FULL (every due Habit
    Done), PARTIAL (some), NONE, NOTHING_DUE or FUTURE.
    """

    DONE = "done"
    PARTIAL = "partial"
    MISSED = "missed"
    OPEN = "open"
    NOT_DUE = "not_due"
    ARCHIVED = "archived"
    BEFORE = "before"
    FUTURE = "future"
    FULL = "full"
    NONE = "none"
    NOTHING_DUE = "nothing_due"


@dataclass(frozen=True)
class FoundEntry:
    """One Entry found by its id, with its Habit and the Unit in force on its Day."""

    entry_id: int
    habit_id: int
    habit_name: str
    day: date
    time: str | None
    quantity: float
    unit: str | None


class HabitError(Exception):
    """A user error, reported back as a one-line message."""


class ArchivedHabitError(HabitError):
    """A record refused because its Habit is Archived; `habit_name` says which, so a front end can offer Restore."""

    def __init__(self, message: str, habit_name: str):
        super().__init__(message)
        self.habit_name = habit_name


WEEKLY_TARGET_RANGE = "A Weekly target must be between 1 and 7."
DAILY_GOAL_MUST_BE_POSITIVE = "A Daily goal must be a number greater than zero."
PICK_A_WEEKDAY = "Pick at least one day of the week."

KEEP = object()
"""Passed to Tracker.edit for a setting that should stay as it is."""


def _clean_name(name: str) -> str:
    """A Habit name without surrounding spaces; blank names are refused."""
    name = name.strip()
    if not name:
        raise HabitError("A Habit's name can't be blank.")
    return name


def _is_positive_number(value: float) -> bool:
    return math.isfinite(value) and value > 0


def _weekday_digits(weekdays: set[int]) -> str:
    return "".join(str(d) for d in sorted(weekdays))


def _check_not_future(day: date, today: date) -> None:
    if day > today:
        raise HabitError(f"{day.isoformat()} is in the future.")


def _check_some_weekdays(weekdays: set[int] | None) -> None:
    """Refuse Weekdays given as none at all (None means none were given)."""
    if weekdays is not None and not weekdays:
        raise HabitError(PICK_A_WEEKDAY)


def _check_settings(settings: Settings) -> None:
    if settings.daily_goal is not None and settings.unit is None:
        raise HabitError("A Daily goal needs a Unit: add --unit, e.g. --unit pages.")
    if settings.daily_goal is not None and not _is_positive_number(settings.daily_goal):
        raise HabitError(DAILY_GOAL_MUST_BE_POSITIVE)
    if settings.weekly_target is not None and not 1 <= settings.weekly_target <= 7:
        raise HabitError(WEEKLY_TARGET_RANGE)


class Tracker:
    def __init__(self, storage: Storage):
        self._storage = storage

    def add_habit(
        self,
        name: str,
        today: date,
        weekdays: set[int] | None = None,
        unit: str | None = None,
        daily_goal: float | None = None,
        weekly_target: int | None = None,
    ) -> str:
        """Add a Habit from today on and say so."""
        name = _clean_name(name)
        self._check_name_free(name)
        if weekly_target is not None and weekdays is not None:
            raise HabitError("Give a Habit Weekdays or a Weekly target, not both.")
        _check_some_weekdays(weekdays)
        days = ALL_WEEKDAYS if weekdays is None else _weekday_digits(weekdays)
        settings = Settings(days, unit, daily_goal, weekly_target)
        _check_settings(settings)
        self._storage.add_habit(name, today, settings)
        return f"Added {name}."

    def edit(
        self,
        name: str,
        today: date,
        weekdays: set[int] | None = None,
        weekly_target: int | None = None,
        unit=KEEP,
        daily_goal=KEEP,
        rename: str | None = None,
    ) -> str:
        """Change a Habit's settings from today on; earlier Days keep the settings they had."""
        habit_id, habit_name = self._habit(name)
        settings = self._storage.settings_on(habit_id, today)
        _check_some_weekdays(weekdays)
        if weekdays is not None:
            settings = settings._replace(weekdays=_weekday_digits(weekdays), weekly_target=None)
        if weekly_target is not None:
            settings = settings._replace(weekdays=ALL_WEEKDAYS, weekly_target=weekly_target)
        if unit is not KEEP:
            settings = settings._replace(unit=unit)
            if unit is None:
                settings = settings._replace(daily_goal=None)
        if daily_goal is not KEEP:
            settings = settings._replace(daily_goal=daily_goal)
        _check_settings(settings)
        if rename is not None:
            rename = _clean_name(rename)
            self._check_name_free(rename, renaming=habit_id)
        settings_changed = settings != self._storage.settings_on(habit_id, today)
        renamed = rename is not None and rename != habit_name
        if not settings_changed and not renamed:
            return f"Nothing to change for {habit_name}."
        if settings_changed:
            self._storage.set_settings(habit_id, today, settings)
        if renamed:
            self._storage.rename_habit(habit_id, rename)
            habit_name = rename
        return f"Updated {habit_name} from {today.isoformat()}."

    def habit_settings(self, today: date) -> list[tuple[str, Settings, bool]]:
        """Each Habit with the settings in force today and whether it is Archived."""
        return [
            (name, self._storage.settings_on(habit_id, today), self._storage.is_archived(habit_id))
            for habit_id, name in self._storage.habits()
        ]

    def archive(self, name: str, today: date) -> str:
        habit_id, habit_name = self._habit(name)
        if self._storage.is_archived(habit_id):
            return f"{habit_name} is already Archived."
        self._storage.archive(habit_id, today)
        return f"Archived {habit_name}. Restore it with: habit restore {habit_name}"

    def restore(self, name: str, today: date) -> str:
        habit_id, habit_name = self._habit(name)
        if not self._storage.is_archived(habit_id):
            return f"{habit_name} isn't Archived."
        self._storage.restore(habit_id, today)
        return f"Restored {habit_name}."

    def habit_name(self, name: str) -> str:
        """The Habit's name as stored, or an error if there is no such Habit."""
        return self._habit(name).name

    def delete(self, name: str, confirmation: str) -> str:
        """Delete a Habit and all its history, if the confirmation names it."""
        habit_id, habit_name = self._habit(name)
        if confirmation.strip().casefold() != habit_name.casefold():
            raise HabitError(f"That didn't match {habit_name}. Nothing deleted.")
        self._storage.delete_habit(habit_id)
        return f"Deleted {habit_name} and all its history."

    def check_in(self, name: str, day: date, today: date) -> str:
        habit_id, habit_name = self._habit(name)
        self._check_recordable(habit_name, habit_id, day, today)
        if self._storage.has_checkin(habit_id, day):
            return f"{habit_name} was already checked in on {day.isoformat()}."
        self._storage.add_checkin(habit_id, day)
        return f"Checked in {habit_name} on {day.isoformat()}."

    def uncheck(self, name: str, day: date) -> str:
        habit_id, habit_name = self._habit(name)
        if not self._storage.remove_checkin(habit_id, day):
            return f"{habit_name} had no Check-in on {day.isoformat()}."
        return f"Removed the Check-in for {habit_name} on {day.isoformat()}."

    def record_entry(
        self, name: str, quantity: float, day: date, at: time | None, today: date
    ) -> "RecordedEntry":
        habit_id, habit_name = self._habit(name)
        if not _is_positive_number(quantity):
            raise HabitError("An Entry's quantity must be a number greater than zero.")
        self._check_recordable(habit_name, habit_id, day, today)
        unit = self._storage.settings_on(habit_id, day).unit
        if unit is None:
            raise HabitError(
                f"{habit_name} has no Unit, so it takes no Entries."
                f" Use 'habit checkin {habit_name}' instead, or give it a Unit."
            )
        entry_id = self._storage.add_entry(habit_id, day, at, quantity)
        message = f"Recorded an Entry of {quantity:g} {unit} for {habit_name} on {day.isoformat()}."
        return RecordedEntry(entry_id, message)

    def day_entries(self, name: str, day: date) -> "DayEntries":
        """A Day's Entries for a Habit: its name, its Unit that Day and each Entry's id, time and quantity."""
        habit_id, habit_name = self._habit(name)
        settings = self._storage.settings_on(habit_id, day)
        unit = settings.unit if settings else None
        return DayEntries(habit_name, unit, self._storage.entries_on(habit_id, day))

    def entries(self, name: str, day: date) -> list[str]:
        """A Day's Entries for a Habit, one line each, with the id to unlog it by."""
        found = self.day_entries(name, day)
        unit = f" {found.unit}" if found.unit else ""
        if not found.rows:
            return [f"No Entries for {found.habit_name} on {day.isoformat()}."]
        return [
            f"#{row.entry_id}  {row.time or '--:--'}  {row.quantity:g}{unit}"
            for row in found.rows
        ]

    def entry(self, entry_id: int) -> FoundEntry | None:
        """The Entry with this id, its Habit and its Unit that Day; None when there is none."""
        stored = self._storage.entry(entry_id)
        if stored is None:
            return None
        settings = self._storage.settings_on(stored.habit_id, stored.day)
        return FoundEntry(
            entry_id, stored.habit_id, self._storage.habit_by_id(stored.habit_id).name,
            stored.day, stored.time, stored.quantity, settings.unit if settings else None,
        )

    def remove_entry(self, entry_id: int) -> str:
        if not self._storage.remove_entry(entry_id):
            raise HabitError(f"No Entry #{entry_id}.")
        return f"Removed Entry #{entry_id}."

    def _check_name_free(self, name: str, renaming: int | None = None) -> None:
        """Refuse a name another Habit already has, ignoring case."""
        taken = self._storage.find_habit(name)
        if taken is not None and taken.id != renaming:
            raise HabitError(f"A Habit named {taken.name} already exists.")

    def _check_recordable(self, habit_name: str, habit_id: int, day: date, today: date) -> None:
        _check_not_future(day, today)
        if self._storage.settings_on(habit_id, day) is None:
            raise HabitError(f"{day.isoformat()} is before {habit_name} was created.")
        if self._storage.is_archived(habit_id) or self._storage.was_archived_on(habit_id, day):
            raise ArchivedHabitError(
                f"{habit_name} is Archived, so it takes no records."
                f" Restore it first with: habit restore {habit_name}",
                habit_name,
            )

    def _habit(self, name: str) -> Habit:
        habit = self._storage.find_habit(name.strip())
        if habit is None:
            raise HabitError(f"No Habit named {name}.")
        return habit

    def _is_due(self, habit_id: int, day: date) -> bool:
        settings = self._storage.settings_on(habit_id, day)
        if settings is None or self._storage.was_archived_on(habit_id, day):
            return False
        if settings.is_weekly:
            done_before = self._done_in_week(habit_id, day - timedelta(days=1), week_of=day)
            return done_before < settings.weekly_target
        return str(day.weekday()) in settings.weekdays

    def _done_in_week(self, habit_id: int, through: date, week_of: date) -> int:
        """How many Days of the Week containing week_of were Done, up to and including through."""
        day = week_of - timedelta(days=week_of.weekday())
        done = 0
        while day <= through:
            done += self._is_done(habit_id, day)
            day += timedelta(days=1)
        return done

    def _is_done(self, habit_id: int, day: date) -> bool:
        if self._storage.has_checkin(habit_id, day):
            return True
        settings = self._storage.settings_on(habit_id, day)
        if settings is None or settings.unit is None:
            return False
        total = self._storage.entries_total(habit_id, day)
        if settings.daily_goal is None:
            return total > 0
        return total >= settings.daily_goal

    def _week_is_partial(self, habit_id: int, monday: date, last_day: date) -> bool:
        """Whether part of a Week was Archived or before the Habit was created."""
        day = monday
        while day <= last_day:
            if self._storage.settings_on(habit_id, day) is None:
                return True
            if self._storage.was_archived_on(habit_id, day):
                return True
            day += timedelta(days=1)
        return False

    def _week_met(
        self, habit_id: int, monday: date, last_day: date, target: int, under_way: bool
    ) -> bool | None:
        """How a Weekly target's Week went, through `last_day`: True if the target was met,
        False if it fell short, and None if it isn't judged, being still `under_way` or partly
        Archived or before the Habit was created. A Week not judged neither extends nor breaks a Streak."""
        if self._done_in_week(habit_id, last_day, week_of=monday) >= target:
            return True
        if under_way or self._week_is_partial(habit_id, monday, last_day):
            return None
        return False

    def _weekly_streak(self, habit_id: int, day: date) -> int:
        """Consecutive Weeks that met the Weekly target, walking back from the given Day's Week.

        The given Day's Week is still under way, so it can extend the Streak but not break it.
        """
        streak = 0
        monday = day - timedelta(days=day.weekday())
        last_day = day
        while self._storage.settings_on(habit_id, last_day) is not None:
            target = self._storage.settings_on(habit_id, last_day).weekly_target
            if target is None:
                break  # A switch from Weekdays: the Streak counts from the switch on.
            met = self._week_met(habit_id, monday, last_day, target, under_way=last_day == day)
            if met is False:
                break
            streak += bool(met)
            monday -= timedelta(weeks=1)
            last_day = monday + timedelta(days=6)
        return streak

    def _weekdays_streak(self, habit_id: int, day: date) -> int:
        """Consecutive Done due Days, walking back from the given Day.

        The given Day is still under way, so it can extend the Streak but not break it.
        """
        streak = 0
        under_way = day
        while (settings := self._storage.settings_on(habit_id, day)) is not None:
            if settings.is_weekly:
                break  # A switch from a Weekly target: the Streak counts from the switch on.
            if self._is_due(habit_id, day):
                if self._is_done(habit_id, day):
                    streak += 1
                elif day != under_way:
                    break
            day -= timedelta(days=1)
        return streak

    def current_streak(self, name: str, today: date) -> int:
        """The Habit's Streak as the Daily Report gives it today: in Weeks for a Weekly target, else in Days."""
        habit_id, _ = self._habit(name)
        settings = self._storage.settings_on(habit_id, today)
        if settings is None:
            return 0
        if settings.is_weekly:
            return self._weekly_streak(habit_id, today)
        return self._weekdays_streak(habit_id, today)

    def best_streak(self, name: str, today: date) -> int:
        """The longest Streak the Habit has had, up to today, by the same rules as the current one.

        Walks forward from the Day it was created; a switch between Weekdays and a Weekly target
        starts a new run, as it does for the current Streak."""
        habit_id, _ = self._habit(name)
        best = run = 0
        weekly = None
        day = self._storage.created_on(habit_id)
        while day <= today:
            settings = self._storage.settings_on(habit_id, day)
            if settings.is_weekly != weekly:
                run, weekly = 0, settings.is_weekly
            if weekly and (day.weekday() == 6 or day == today):  # A Week's end, or this Week so far.
                monday = day - timedelta(days=day.weekday())
                met = self._week_met(habit_id, monday, day, settings.weekly_target, under_way=day == today)
                run = 0 if met is False else run + bool(met)
            elif not weekly and self._is_due(habit_id, day):
                if self._is_done(habit_id, day):
                    run += 1
                elif day != today:
                    run = 0
            best = max(best, run)
            day += timedelta(days=1)
        return max(best, self.current_streak(name, today))

    def recent_done(self, name: str, today: date, due_days: int = 30) -> Tally:
        """How many of the Habit's last `due_days` due Days were Done, out of how many were due.

        Days it wasn't due (Archived ones too) don't count. Today is still under way, so it
        counts only once Done; a young Habit counts the due Days it has had."""
        habit_id, _ = self._habit(name)
        created = self._storage.created_on(habit_id)
        done = due = 0
        day = today
        while day >= created and due < due_days:
            if self._is_due(habit_id, day):
                finished = self._is_done(habit_id, day)
                if finished or day != today:
                    due += 1
                    done += finished
            day -= timedelta(days=1)
        return Tally(done, due)

    def recent_weeks_met(self, name: str, today: date, weeks: int = 4) -> Tally:
        """How many of a Weekly target's last `weeks` Weeks judged met the target, out of how many.

        Judged as the Streak judges them: this Week is still under way, so it counts only once met;
        a short Week that was partly Archived or before the Habit was created is left out; and only
        Weeks since the latest switch to a Weekly target count."""
        habit_id, _ = self._habit(name)
        met = counted = 0
        monday = today - timedelta(days=today.weekday())
        last_day = today
        while counted < weeks and (settings := self._storage.settings_on(habit_id, last_day)) is not None:
            if settings.weekly_target is None:
                break
            week = self._week_met(habit_id, monday, last_day, settings.weekly_target, under_way=last_day == today)
            if week is not None:
                met += week
                counted += 1
            monday -= timedelta(weeks=1)
            last_day = monday + timedelta(days=6)
        return Tally(met, counted)

    def day_status(self, name: str, day: date, today: date) -> DayStatus:
        """How a Day went for the Habit, for a heatmap (see DayStatus).

        A Weekly target's undone Day is MISSED only in a finished Week that fell short of the
        target; on its own it was no miss."""
        habit_id, _ = self._habit(name)
        if day > today:
            return DayStatus.FUTURE
        settings = self._storage.settings_on(habit_id, day)
        if settings is None:
            return DayStatus.BEFORE
        if self._storage.was_archived_on(habit_id, day):
            return DayStatus.ARCHIVED
        if self._is_done(habit_id, day):
            return DayStatus.DONE
        if self._storage.entries_total(habit_id, day) > 0:
            return DayStatus.PARTIAL
        if not self._is_due(habit_id, day):
            return DayStatus.NOT_DUE
        if day == today:
            return DayStatus.OPEN
        if settings.is_weekly:
            sunday = day + timedelta(days=6 - day.weekday())
            week_over = sunday < today
            if not week_over or self._done_in_week(habit_id, sunday, week_of=day) >= settings.weekly_target:
                return DayStatus.NOT_DUE
        return DayStatus.MISSED

    def daily_report(self, day: date, today: date) -> DailyReport:
        _check_not_future(day, today)
        report = DailyReport(day, due=[], not_due=[])
        for habit_id, name in self._storage.habits():
            settings = self._storage.settings_on(habit_id, day)
            if settings is None or self._storage.was_archived_on(habit_id, day):
                continue  # Not yet created, or Archived, on this Day.
            if settings.is_weekly:
                streak = self._weekly_streak(habit_id, day)
            else:
                streak = self._weekdays_streak(habit_id, day)
            line = ReportLine(
                name,
                done=self._is_done(habit_id, day),
                streak=streak,
                streak_in_weeks=settings.is_weekly,
                unit=settings.unit,
                total=self._storage.entries_total(habit_id, day),
                daily_goal=settings.daily_goal,
                weekly_target=settings.weekly_target,
                done_this_week=self._done_in_week(habit_id, day, week_of=day),
            )
            (report.due if self._is_due(habit_id, day) else report.not_due).append(line)
        return report
