"""Command-line entry point for the habit tracker."""

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

from habit_tracker.domain import DailyReport, HabitError, Tracker
from habit_tracker.storage import Storage


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="habit", description="Track your Habits.")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="add a Habit, due every Day")
    add.add_argument("name")

    checkin = commands.add_parser("checkin", help="record a Check-in for today")
    checkin.add_argument("name")

    commands.add_parser("report", help="show today's Daily Report")
    return parser


def _default_db_path() -> Path:
    from_env = os.environ.get("HABIT_TRACKER_DB")
    if from_env:
        return Path(from_env)
    return Path.home() / ".habit-tracker.db"


def _print_report(report: DailyReport) -> None:
    print(f"Daily Report for {report.day.isoformat()}")
    if not report.due:
        print("  No Habits yet. Add one with: habit add NAME")
    for line in report.due:
        marker = "[x]" if line.done else "[ ]"
        print(f"  {marker} {line.name}")


def main(argv=None, *, now=None, db_path=None) -> int:
    try:
        args = _parser().parse_args(sys.argv[1:] if argv is None else argv)
    except SystemExit as exit:
        return exit.code or 0
    now = now or datetime.now()
    today = now.date()

    storage = Storage(Path(db_path) if db_path else _default_db_path())
    try:
        tracker = Tracker(storage)
        if args.command == "add":
            tracker.add_habit(args.name, today)
            print(f"Added {args.name}.")
        elif args.command == "checkin":
            print(tracker.check_in(args.name, today))
        elif args.command == "report":
            _print_report(tracker.daily_report(today))
        return 0
    except HabitError as error:
        print(error, file=sys.stderr)
        return 1
    finally:
        storage.close()


if __name__ == "__main__":
    sys.exit(main())
