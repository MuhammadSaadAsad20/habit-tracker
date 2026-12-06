"""Habit-tracking rules: what is due on a Day and whether it is Done."""

from dataclasses import dataclass
from datetime import date, time, timedelta

from habit_tracker.storage import ALL_WEEKDAYS, Settings, Storage


@dataclass
class ReportLine:
    name: str
    done: bool
    streak: int = 0
    unit: str | None = None
    total: float = 0
    daily_goal: float | None = None


@dataclass
class DailyReport:
    day: date
    due: list[ReportLine]
    not_due: list[ReportLine]


class HabitError(Exception):
    """A user error, reported back as a one-line message."""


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
    ) -> None:
        existing = self._storage.find_habit(name)
        if existing is not None:
            raise HabitError(f"A Habit named {existing[1]} already exists.")
        if daily_goal is not None and unit is None:
            raise HabitError("A Daily goal needs a Unit: add --unit, e.g. --unit pages.")
        days = ALL_WEEKDAYS if weekdays is None else "".join(str(d) for d in sorted(weekdays))
        self._storage.add_habit(name, today, Settings(days, unit, daily_goal))

    def check_in(self, name: str, day: date, today: date) -> str:
        habit_id, habit_name = self._habit(name)
        self._check_recordable(habit_name, habit_id, day, today)
        if self._storage.has_checkin(habit_id, day):
            return f"{habit_name} was already checked in on {day.isoformat()}."
        self._storage.add_checkin(habit_id, day)
        return f"Checked in {habit_name} on {day.isoformat()}."

    def log(self, name: str, quantity: float, day: date, at: time | None, today: date) -> str:
        habit_id, habit_name = self._habit(name)
        if quantity <= 0:
            raise HabitError("An Entry's quantity must be greater than zero.")
        self._check_recordable(habit_name, habit_id, day, today)
        unit = self._storage.settings_on(habit_id, day).unit
        if unit is None:
            raise HabitError(
                f"{habit_name} has no Unit, so it takes no Entries."
                f" Use 'habit checkin {habit_name}' instead, or give it a Unit."
            )
        self._storage.add_entry(habit_id, day, at, quantity)
        return f"Logged {quantity:g} {unit} of {habit_name} on {day.isoformat()}."

    def _check_recordable(self, habit_name: str, habit_id: int, day: date, today: date) -> None:
        if day > today:
            raise HabitError(f"{day.isoformat()} is in the future.")
        if self._storage.settings_on(habit_id, day) is None:
            raise HabitError(f"{day.isoformat()} is before {habit_name} was created.")

    def _habit(self, name: str) -> tuple[int, str]:
        habit = self._storage.find_habit(name)
        if habit is None:
            raise HabitError(f"No Habit named {name}.")
        return habit

    def _is_due(self, habit_id: int, day: date) -> bool:
        settings = self._storage.settings_on(habit_id, day)
        return settings is not None and str(day.weekday()) in settings.weekdays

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

    def _streak(self, habit_id: int, day: date) -> int:
        """Consecutive Done due Days, walking back from the given Day.

        The given Day is still under way, so it can extend the Streak but not break it.
        """
        streak = 0
        under_way = day
        while self._storage.settings_on(habit_id, day) is not None:
            if self._is_due(habit_id, day):
                if self._is_done(habit_id, day):
                    streak += 1
                elif day != under_way:
                    break
            day -= timedelta(days=1)
        return streak

    def daily_report(self, day: date, today: date) -> DailyReport:
        if day > today:
            raise HabitError(f"{day.isoformat()} is in the future.")
        report = DailyReport(day, due=[], not_due=[])
        for habit_id, name in self._storage.habits():
            settings = self._storage.settings_on(habit_id, day)
            line = ReportLine(
                name,
                done=self._is_done(habit_id, day),
                streak=self._streak(habit_id, day),
                unit=settings.unit if settings else None,
                total=self._storage.entries_total(habit_id, day),
                daily_goal=settings.daily_goal if settings else None,
            )
            (report.due if self._is_due(habit_id, day) else report.not_due).append(line)
        return report
