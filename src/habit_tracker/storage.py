"""SQLite storage for Habits, their dated settings and their records."""

import sqlite3
from datetime import date
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS habits (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    folded_name TEXT NOT NULL UNIQUE,
    created_day TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS habit_settings (
    habit_id INTEGER NOT NULL REFERENCES habits(id) ON DELETE CASCADE,
    effective_from TEXT NOT NULL,
    weekdays TEXT NOT NULL,
    PRIMARY KEY (habit_id, effective_from)
);
CREATE TABLE IF NOT EXISTS checkins (
    habit_id INTEGER NOT NULL REFERENCES habits(id) ON DELETE CASCADE,
    day TEXT NOT NULL,
    PRIMARY KEY (habit_id, day)
);
"""

ALL_WEEKDAYS = "0123456"


class Storage:
    def __init__(self, path: Path):
        self._db = sqlite3.connect(path)
        self._db.execute("PRAGMA foreign_keys = ON")
        self._db.executescript(SCHEMA)

    def close(self) -> None:
        self._db.close()

    def add_habit(self, name: str, created: date, weekdays: str = ALL_WEEKDAYS) -> None:
        with self._db:
            cursor = self._db.execute(
                "INSERT INTO habits (name, folded_name, created_day) VALUES (?, ?, ?)",
                (name, name.casefold(), created.isoformat()),
            )
            self._db.execute(
                "INSERT INTO habit_settings (habit_id, effective_from, weekdays) VALUES (?, ?, ?)",
                (cursor.lastrowid, created.isoformat(), weekdays),
            )

    def find_habit(self, name: str) -> tuple[int, str] | None:
        return self._db.execute(
            "SELECT id, name FROM habits WHERE folded_name = ?", (name.casefold(),)
        ).fetchone()

    def habits(self) -> list[tuple[int, str]]:
        return self._db.execute("SELECT id, name FROM habits ORDER BY id").fetchall()

    def weekdays_on(self, habit_id: int, day: date) -> str | None:
        """The Weekdays in force on a Day, or None before the Habit existed."""
        row = self._db.execute(
            "SELECT weekdays FROM habit_settings WHERE habit_id = ? AND effective_from <= ?"
            " ORDER BY effective_from DESC LIMIT 1",
            (habit_id, day.isoformat()),
        ).fetchone()
        return row[0] if row else None

    def add_checkin(self, habit_id: int, day: date) -> None:
        with self._db:
            self._db.execute(
                "INSERT INTO checkins (habit_id, day) VALUES (?, ?)",
                (habit_id, day.isoformat()),
            )

    def has_checkin(self, habit_id: int, day: date) -> bool:
        row = self._db.execute(
            "SELECT 1 FROM checkins WHERE habit_id = ? AND day = ?",
            (habit_id, day.isoformat()),
        ).fetchone()
        return row is not None
