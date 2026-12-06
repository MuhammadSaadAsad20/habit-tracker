"""Command-line entry point for the habit tracker."""

import argparse
import os
import sys
from datetime import date, datetime, time
from pathlib import Path

from habit_tracker.domain import DailyReport, HabitError, Tracker
from habit_tracker.storage import Storage


DAY_NAMES = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def _weekdays(text: str) -> set[int]:
    days = set()
    for part in text.split(","):
        name = part.strip().lower()[:3]
        if name not in DAY_NAMES:
            raise argparse.ArgumentTypeError(f"{part!r} is not a day of the week")
        days.add(DAY_NAMES.index(name))
    return days


def _day(text: str) -> date:
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a date; use YYYY-MM-DD") from None


def _time(text: str) -> time:
    try:
        return datetime.strptime(text, "%H:%M").time()
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a time; use HH:MM") from None


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="habit", description="Track your Habits.")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="add a Habit, due every Day unless --days is given")
    add.add_argument("name")
    add.add_argument("--days", type=_weekdays, help="Weekdays it is due, e.g. mon,wed,fri")
    add.add_argument("--unit", help="what it is measured in, e.g. pages")
    add.add_argument("--goal", type=float, help="Daily goal, in the Unit")
    add.add_argument("--weekly", type=int, metavar="N", help="Weekly target: Done on N Days a Week")

    checkin = commands.add_parser("checkin", help="record a Check-in, today unless --day is given")
    checkin.add_argument("name")
    checkin.add_argument("--day", type=_day, help="a past Day, YYYY-MM-DD")

    log = commands.add_parser("log", help="record an Entry for a measured Habit")
    log.add_argument("name")
    log.add_argument("quantity", type=float)
    log.add_argument("--day", type=_day, help="a past Day, YYYY-MM-DD")
    log.add_argument("--time", type=_time, help="time of day, HH:MM (optional when backfilling)")

    report = commands.add_parser("report", help="show the Daily Report, today unless --day is given")
    report.add_argument("--day", type=_day, help="a past Day, YYYY-MM-DD")
    return parser


def _default_db_path() -> Path:
    from_env = os.environ.get("HABIT_TRACKER_DB")
    if from_env:
        return Path(from_env)
    return Path.home() / ".habit-tracker.db"


def _amount(line) -> str:
    text = ""
    if line.unit is not None and line.daily_goal is None:
        text += f"  {line.total:g} {line.unit}"
    elif line.unit is not None:
        text += f"  {line.total:g}/{line.daily_goal:g} {line.unit}"
    if line.weekly_target is not None:
        text += f"  {line.done_this_week}/{line.weekly_target} this week"
    return text


def _print_report(report: DailyReport) -> None:
    print(f"Daily Report for {report.day.isoformat()}")
    if not report.due and not report.not_due:
        print("  No Habits yet. Add one with: habit add NAME")
        return
    print("Due")
    for line in report.due:
        marker = "[x]" if line.done else "[ ]"
        period = "week" if line.streak_in_weeks else "day"
        plural = "" if line.streak == 1 else "s"
        print(f"  {marker} {line.name}{_amount(line)}  streak {line.streak} {period}{plural}")
    if report.not_due:
        print("Not due")
        for line in report.not_due:
            extra = " (checked in)" if line.done else ""
            print(f"  {line.name}{extra}")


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
            tracker.add_habit(args.name, today, args.days, args.unit, args.goal, args.weekly)
            print(f"Added {args.name}.")
        elif args.command == "checkin":
            print(tracker.check_in(args.name, args.day or today, today))
        elif args.command == "log":
            if args.day is None:
                day, at = today, args.time or now.time()
            else:
                day, at = args.day, args.time
            print(tracker.log(args.name, args.quantity, day, at, today))
        elif args.command == "report":
            _print_report(tracker.daily_report(args.day or today, today))
        return 0
    except HabitError as error:
        print(error, file=sys.stderr)
        return 1
    finally:
        storage.close()


if __name__ == "__main__":
    sys.exit(main())
