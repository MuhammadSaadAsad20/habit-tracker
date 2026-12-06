"""Habit-tracking rules: what is due on a Day and whether it is Done."""

from dataclasses import dataclass
from datetime import date, timedelta

from habit_tracker.storage import Storage


@dataclass
class ReportLine:
    name: str
    done: bool
    streak: int = 0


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

    def add_habit(self, name: str, today: date, weekdays: set[int] | None = None) -> None:
        existing = self._storage.find_habit(name)
        if existing is not None:
            raise HabitError(f"A Habit named {existing[1]} already exists.")
        if weekdays is None:
            self._storage.add_habit(name, today)
        else:
            self._storage.add_habit(name, today, "".join(str(d) for d in sorted(weekdays)))

    def check_in(self, name: str, day: date, today: date) -> str:
        habit_id, habit_name = self._habit(name)
        if day > today:
            raise HabitError(f"{day.isoformat()} is in the future.")
        if self._storage.weekdays_on(habit_id, day) is None:
            raise HabitError(f"{day.isoformat()} is before {habit_name} was created.")
        if self._storage.has_checkin(habit_id, day):
            return f"{habit_name} was already checked in on {day.isoformat()}."
        self._storage.add_checkin(habit_id, day)
        return f"Checked in {habit_name} on {day.isoformat()}."

    def _habit(self, name: str) -> tuple[int, str]:
        habit = self._storage.find_habit(name)
        if habit is None:
            raise HabitError(f"No Habit named {name}.")
        return habit

    def _is_due(self, habit_id: int, day: date) -> bool:
        weekdays = self._storage.weekdays_on(habit_id, day)
        return weekdays is not None and str(day.weekday()) in weekdays

    def _streak(self, habit_id: int, day: date) -> int:
        """Consecutive Done due Days, walking back from the given Day.

        The given Day is still under way, so it can extend the Streak but not break it.
        """
        streak = 0
        under_way = day
        while self._storage.weekdays_on(habit_id, day) is not None:
            if self._is_due(habit_id, day):
                if self._storage.has_checkin(habit_id, day):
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
            line = ReportLine(
                name,
                done=self._storage.has_checkin(habit_id, day),
                streak=self._streak(habit_id, day),
            )
            (report.due if self._is_due(habit_id, day) else report.not_due).append(line)
        return report
