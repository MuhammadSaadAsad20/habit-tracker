"""Habit-tracking rules: what is due on a Day and whether it is Done."""

from dataclasses import dataclass
from datetime import date

from habit_tracker.storage import Storage


@dataclass
class ReportLine:
    name: str
    done: bool


@dataclass
class DailyReport:
    day: date
    due: list[ReportLine]


class HabitError(Exception):
    """A user error, reported back as a one-line message."""


class Tracker:
    def __init__(self, storage: Storage):
        self._storage = storage

    def add_habit(self, name: str, today: date) -> None:
        existing = self._storage.find_habit(name)
        if existing is not None:
            raise HabitError(f"A Habit named {existing[1]} already exists.")
        self._storage.add_habit(name, today)

    def check_in(self, name: str, day: date) -> str:
        habit_id, habit_name = self._habit(name)
        if self._storage.has_checkin(habit_id, day):
            return f"{habit_name} was already checked in on {day.isoformat()}."
        self._storage.add_checkin(habit_id, day)
        return f"Checked in {habit_name}."

    def _habit(self, name: str) -> tuple[int, str]:
        habit = self._storage.find_habit(name)
        if habit is None:
            raise HabitError(f"No Habit named {name}.")
        return habit

    def daily_report(self, day: date) -> DailyReport:
        due = [
            ReportLine(name, done=self._storage.has_checkin(habit_id, day))
            for habit_id, name in self._storage.habits()
        ]
        return DailyReport(day, due)
