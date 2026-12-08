"""SQLite storage for Habits, their dated settings and their records."""

import os
import sqlite3
from datetime import date, time
from pathlib import Path
from typing import NamedTuple


def default_db_path() -> Path:
    """Where the database lives: $HABIT_TRACKER_DB, otherwise ~/.habit-tracker.db."""
    from_env = os.environ.get("HABIT_TRACKER_DB")
    if from_env:
        return Path(from_env)
    return Path.home() / ".habit-tracker.db"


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
    unit TEXT,
    daily_goal REAL,
    weekly_target INTEGER,
    PRIMARY KEY (habit_id, effective_from)
);
CREATE TABLE IF NOT EXISTS checkins (
    habit_id INTEGER NOT NULL REFERENCES habits(id) ON DELETE CASCADE,
    day TEXT NOT NULL,
    PRIMARY KEY (habit_id, day)
);
CREATE TABLE IF NOT EXISTS archive_periods (
    habit_id INTEGER NOT NULL REFERENCES habits(id) ON DELETE CASCADE,
    from_day TEXT NOT NULL,
    to_day TEXT
);
CREATE TABLE IF NOT EXISTS entries (
    id INTEGER PRIMARY KEY,
    habit_id INTEGER NOT NULL REFERENCES habits(id) ON DELETE CASCADE,
    day TEXT NOT NULL,
    time TEXT,
    quantity REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS habit_looks (
    habit_id INTEGER PRIMARY KEY REFERENCES habits(id) ON DELETE CASCADE,
    colour TEXT,
    emoji TEXT,
    icon TEXT
);
"""
# habit_looks is the web app's: a Habit's chosen gem colour, icon and emoji (NULL: not chosen).
# Neither the domain nor the CLI reads it. Databases from before icons gain the column on opening.

ALL_WEEKDAYS = "0123456"


class Settings(NamedTuple):
    """A Habit's settings in force on some Day."""

    weekdays: str
    unit: str | None
    daily_goal: float | None
    weekly_target: int | None = None

    @property
    def is_weekly(self) -> bool:
        """Whether the Schedule is a Weekly target rather than Weekdays."""
        return self.weekly_target is not None

    @property
    def is_daily(self) -> bool:
        """Whether the Schedule is all seven Weekdays."""
        return not self.is_weekly and self.weekdays == ALL_WEEKDAYS


class Habit(NamedTuple):
    id: int
    name: str


class EntryRow(NamedTuple):
    """One Entry as stored: its id, its time ("HH:MM", or None when backfilled) and its quantity."""

    entry_id: int
    time: str | None
    quantity: float


class StoredEntry(NamedTuple):
    """One Entry found by its id: whose it is, its Day, its quantity and its time ("HH:MM", or None)."""

    habit_id: int
    day: date
    quantity: float
    time: str | None = None


class ChosenLook(NamedTuple):
    """The web app's chosen colour, emoji and icon for a Habit; None for each left automatic."""

    colour: str | None = None
    emoji: str | None = None
    icon: str | None = None


class Storage:
    def __init__(self, path: Path):
        self._db = sqlite3.connect(path)
        self._db.execute("PRAGMA foreign_keys = ON")
        self._db.executescript(SCHEMA)
        self._add_missing_columns()

    def _add_missing_columns(self) -> None:
        """Upgrade a database made before habit_looks had an icon column, in place."""
        columns = {row[1] for row in self._db.execute("PRAGMA table_info(habit_looks)")}
        if "icon" not in columns:
            with self._db:
                self._db.execute("ALTER TABLE habit_looks ADD COLUMN icon TEXT")

    def close(self) -> None:
        self._db.close()

    def add_habit(self, name: str, created: date, settings: Settings) -> None:
        with self._db:
            cursor = self._db.execute(
                "INSERT INTO habits (name, folded_name, created_day) VALUES (?, ?, ?)",
                (name, name.casefold(), created.isoformat()),
            )
            self._db.execute(
                "INSERT INTO habit_settings"
                " (habit_id, effective_from, weekdays, unit, daily_goal, weekly_target)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (cursor.lastrowid, created.isoformat(), *settings),
            )

    def set_settings(self, habit_id: int, effective_from: date, settings: Settings) -> None:
        """Record settings in force from a Day, replacing any change made that same Day."""
        with self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO habit_settings"
                " (habit_id, effective_from, weekdays, unit, daily_goal, weekly_target)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (habit_id, effective_from.isoformat(), *settings),
            )

    def rename_habit(self, habit_id: int, name: str) -> None:
        with self._db:
            self._db.execute(
                "UPDATE habits SET name = ?, folded_name = ? WHERE id = ?",
                (name, name.casefold(), habit_id),
            )

    def find_habit(self, name: str) -> Habit | None:
        row = self._db.execute(
            "SELECT id, name FROM habits WHERE folded_name = ?", (name.casefold(),)
        ).fetchone()
        return Habit(*row) if row else None

    def habit_by_id(self, habit_id: int) -> Habit | None:
        row = self._db.execute("SELECT id, name FROM habits WHERE id = ?", (habit_id,)).fetchone()
        return Habit(*row) if row else None

    def created_on(self, habit_id: int) -> date:
        """The Day the Habit was created."""
        row = self._db.execute("SELECT created_day FROM habits WHERE id = ?", (habit_id,)).fetchone()
        return date.fromisoformat(row[0])

    def habits(self) -> list[Habit]:
        rows = self._db.execute("SELECT id, name FROM habits ORDER BY id").fetchall()
        return [Habit(*row) for row in rows]

    def settings_on(self, habit_id: int, day: date) -> Settings | None:
        """The settings in force on a Day, or None before the Habit existed."""
        row = self._db.execute(
            "SELECT weekdays, unit, daily_goal, weekly_target FROM habit_settings"
            " WHERE habit_id = ? AND effective_from <= ?"
            " ORDER BY effective_from DESC LIMIT 1",
            (habit_id, day.isoformat()),
        ).fetchone()
        return Settings(*row) if row else None

    def add_checkin(self, habit_id: int, day: date) -> None:
        with self._db:
            self._db.execute(
                "INSERT INTO checkins (habit_id, day) VALUES (?, ?)",
                (habit_id, day.isoformat()),
            )

    def remove_checkin(self, habit_id: int, day: date) -> bool:
        with self._db:
            cursor = self._db.execute(
                "DELETE FROM checkins WHERE habit_id = ? AND day = ?",
                (habit_id, day.isoformat()),
            )
        return cursor.rowcount > 0

    def has_checkin(self, habit_id: int, day: date) -> bool:
        row = self._db.execute(
            "SELECT 1 FROM checkins WHERE habit_id = ? AND day = ?",
            (habit_id, day.isoformat()),
        ).fetchone()
        return row is not None

    def add_entry(self, habit_id: int, day: date, at: time | None, quantity: float) -> int:
        """Store an Entry and return its id."""
        with self._db:
            cursor = self._db.execute(
                "INSERT INTO entries (habit_id, day, time, quantity) VALUES (?, ?, ?, ?)",
                (habit_id, day.isoformat(), at.strftime("%H:%M") if at else None, quantity),
            )
        return cursor.lastrowid

    def entries_total(self, habit_id: int, day: date) -> float:
        (total,) = self._db.execute(
            "SELECT COALESCE(SUM(quantity), 0) FROM entries WHERE habit_id = ? AND day = ?",
            (habit_id, day.isoformat()),
        ).fetchone()
        return total

    def entries_on(self, habit_id: int, day: date) -> list[EntryRow]:
        rows = self._db.execute(
            "SELECT id, time, quantity FROM entries WHERE habit_id = ? AND day = ?"
            " ORDER BY time IS NULL, time, id",
            (habit_id, day.isoformat()),
        ).fetchall()
        return [EntryRow(*row) for row in rows]

    def entry(self, entry_id: int) -> StoredEntry | None:
        row = self._db.execute(
            "SELECT habit_id, day, quantity, time FROM entries WHERE id = ?", (entry_id,)
        ).fetchone()
        return StoredEntry(row[0], date.fromisoformat(row[1]), row[2], row[3]) if row else None

    def remove_entry(self, entry_id: int) -> bool:
        with self._db:
            cursor = self._db.execute("DELETE FROM entries WHERE id = ?", (entry_id,))
        return cursor.rowcount > 0

    def archive(self, habit_id: int, day: date) -> None:
        """Start an archive period on a Day; it stays open until restored."""
        with self._db:
            self._db.execute(
                "INSERT INTO archive_periods (habit_id, from_day) VALUES (?, ?)",
                (habit_id, day.isoformat()),
            )

    def restore(self, habit_id: int, day: date) -> None:
        """Close the open archive period: archived through the Day before this one."""
        with self._db:
            self._db.execute(
                "UPDATE archive_periods SET to_day = ? WHERE habit_id = ? AND to_day IS NULL",
                (day.isoformat(), habit_id),
            )

    def is_archived(self, habit_id: int) -> bool:
        row = self._db.execute(
            "SELECT 1 FROM archive_periods WHERE habit_id = ? AND to_day IS NULL", (habit_id,)
        ).fetchone()
        return row is not None

    def was_archived_on(self, habit_id: int, day: date) -> bool:
        row = self._db.execute(
            "SELECT 1 FROM archive_periods WHERE habit_id = ? AND from_day <= ?"
            " AND (to_day IS NULL OR ? < to_day)",
            (habit_id, day.isoformat(), day.isoformat()),
        ).fetchone()
        return row is not None

    def chosen_look(self, habit_id: int) -> ChosenLook:
        """The colour, emoji and icon chosen for a Habit in the web app; None for each not chosen."""
        row = self._db.execute(
            "SELECT colour, emoji, icon FROM habit_looks WHERE habit_id = ?", (habit_id,)
        ).fetchone()
        return ChosenLook(*row) if row else ChosenLook()

    def set_look(self, habit_id: int, look: ChosenLook) -> None:
        """Choose a Habit's looks; None leaves that one to its default (all None: forget the row)."""
        with self._db:
            if look == ChosenLook():
                self._db.execute("DELETE FROM habit_looks WHERE habit_id = ?", (habit_id,))
            else:
                self._db.execute(
                    "INSERT OR REPLACE INTO habit_looks (habit_id, colour, emoji, icon) VALUES (?, ?, ?, ?)",
                    (habit_id, look.colour, look.emoji, look.icon),
                )

    def delete_habit(self, habit_id: int) -> None:
        """Delete a Habit; its settings, archive periods, Check-ins and Entries cascade."""
        with self._db:
            self._db.execute("DELETE FROM habits WHERE id = ?", (habit_id,))
