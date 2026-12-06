"""Command-line entry point for the habit tracker."""

import argparse
import os
import sys
from datetime import date, datetime, time
from pathlib import Path

from habit_tracker.domain import KEEP, DailyReport, HabitError, Tracker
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


class _Parser(argparse.ArgumentParser):
    """An argument parser whose errors are a single line."""

    def error(self, message: str):
        self.exit(2, f"{self.prog}: {message} (see '{self.prog} --help')\n")


def _parser() -> argparse.ArgumentParser:
    parser = _Parser(prog="habit", description="Track your Habits.")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="add a Habit, due every Day unless --days is given")
    add.add_argument("name")
    add.add_argument("--days", type=_weekdays, help="Weekdays it is due, e.g. mon,wed,fri")
    add.add_argument("--unit", help="what it is measured in, e.g. pages")
    add.add_argument("--goal", type=float, help="Daily goal, in the Unit")
    add.add_argument("--weekly", type=int, metavar="N", help="Weekly target: Done on N Days a Week")

    edit = commands.add_parser("edit", help="change a Habit's settings from today on")
    edit.add_argument("name")
    schedule = edit.add_mutually_exclusive_group()
    schedule.add_argument("--days", type=_weekdays, help="due on these Weekdays, e.g. mon,wed,fri")
    schedule.add_argument("--daily", action="store_true", help="due every Day")
    schedule.add_argument("--weekly", type=int, metavar="N", help="Weekly target: Done on N Days a Week")
    unit = edit.add_mutually_exclusive_group()
    unit.add_argument("--unit", help="measure it in this Unit, e.g. pages")
    unit.add_argument("--no-unit", action="store_true", help="stop measuring it (also drops the Daily goal)")
    goal = edit.add_mutually_exclusive_group()
    goal.add_argument("--goal", type=float, help="Daily goal, in the Unit")
    goal.add_argument("--no-goal", action="store_true", help="remove the Daily goal")
    edit.add_argument("--rename", metavar="NEW", help="give it a new name, keeping its history")

    commands.add_parser("list", help="list your Habits and their settings")

    archive = commands.add_parser("archive", help="set a Habit aside, keeping its history")
    archive.add_argument("name")
    restore = commands.add_parser("restore", help="bring back an Archived Habit")
    restore.add_argument("name")

    delete = commands.add_parser("delete", help="permanently delete a Habit and its history")
    delete.add_argument("name")

    checkin = commands.add_parser("checkin", help="record a Check-in, today unless --day is given")
    checkin.add_argument("name")
    checkin.add_argument("--day", type=_day, help="a past Day, YYYY-MM-DD")

    uncheck = commands.add_parser("uncheck", help="remove a Check-in, today unless --day is given")
    uncheck.add_argument("name")
    uncheck.add_argument("--day", type=_day, help="a past Day, YYYY-MM-DD")

    log = commands.add_parser("log", help="record an Entry for a measured Habit")
    log.add_argument("name")
    log.add_argument("quantity", type=float)
    log.add_argument("--day", type=_day, help="a past Day, YYYY-MM-DD")
    log.add_argument("--time", type=_time, help="time of day, HH:MM (optional when backfilling)")

    entries = commands.add_parser("entries", help="list a Day's Entries, today unless --day is given")
    entries.add_argument("name")
    entries.add_argument("--day", type=_day, help="a past Day, YYYY-MM-DD")

    unlog = commands.add_parser("unlog", help="remove an Entry by the id 'entries' shows")
    unlog.add_argument("entry_id", type=int, metavar="ID")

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


def _describe(settings) -> str:
    if settings.weekly_target is not None:
        text = f"{settings.weekly_target} times a week"
    elif settings.weekdays == "0123456":
        text = "daily"
    else:
        text = ", ".join(DAY_NAMES[int(d)].title() for d in settings.weekdays)
    if settings.unit is not None:
        text += f"  in {settings.unit}"
    if settings.daily_goal is not None:
        text += f", Daily goal {settings.daily_goal:g}"
    return text


def _print_list(habits) -> None:
    if not habits:
        print("No Habits yet. Add one with: habit add NAME")
        return
    print("Habits")
    for name, settings, archived in habits:
        if not archived:
            print(f"  {name}  {_describe(settings)}")
    archived_habits = [(name, settings) for name, settings, archived in habits if archived]
    if archived_habits:
        print("Archived")
        for name, settings in archived_habits:
            print(f"  {name}  {_describe(settings)}")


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
            done = " (Done)" if line.done else ""
            print(f"  {line.name}{_amount(line)}{done}")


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
            print(f"Added {args.name.strip()}.")
        elif args.command == "edit":
            weekdays = set(range(7)) if args.daily else args.days
            unit = None if args.no_unit else (KEEP if args.unit is None else args.unit)
            goal = None if args.no_goal else (KEEP if args.goal is None else args.goal)
            print(tracker.edit(args.name, today, weekdays, args.weekly, unit, goal, args.rename))
        elif args.command == "list":
            _print_list(tracker.habit_settings(today))
        elif args.command == "archive":
            print(tracker.archive(args.name, today))
        elif args.command == "restore":
            print(tracker.restore(args.name, today))
        elif args.command == "delete":
            habit_name = tracker.habit_name(args.name)
            print(f"This permanently deletes {habit_name} and all its Check-ins and Entries.")
            try:
                typed = input("Type the Habit's name to confirm: ")
            except EOFError:
                typed = ""
            print(tracker.delete(args.name, typed))
        elif args.command == "checkin":
            print(tracker.check_in(args.name, args.day or today, today))
        elif args.command == "uncheck":
            print(tracker.uncheck(args.name, args.day or today))
        elif args.command == "log":
            if args.day is None:
                day, at = today, args.time or now.time()
            else:
                day, at = args.day, args.time
            print(tracker.log(args.name, args.quantity, day, at, today))
        elif args.command == "entries":
            for line in tracker.entries(args.name, args.day or today):
                print(line)
        elif args.command == "unlog":
            print(tracker.unlog(args.entry_id))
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
