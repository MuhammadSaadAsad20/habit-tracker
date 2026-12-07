"""The Daily Report: GET /api/report, today's report as the Today tab draws it."""

from datetime import date

from habit_tracker.domain import ReportLine
from habit_tracker.report_text import progress_text, streak_text
from habit_tracker.web.http import Context, Request, Routes, Session
from habit_tracker.web.looks import look_of

routes = Routes()


@routes.get("/api/report")
def get_report(request: Request, context: Context):
    """The Daily Report for `?day=` (History), today without one."""
    return report_for(context.day(request.query.get("day")), context)


def report_for(day: date, context: Context) -> dict:
    """A Day's Daily Report as the Today and History tabs draw it; a future Day is refused."""
    today = context.today()
    with context.open() as session:
        report = session.tracker.daily_report(day, today)
        due = [report_card(session, line) for line in report.due]
        not_due = [report_card(session, line) for line in report.not_due]
    done_count = sum(row["done"] for row in due)
    return {
        "day": day.isoformat(),
        "heading": _heading(day),
        "is_today": day == today,
        "due": due,
        "not_due": not_due,
        "done_count": done_count,
        "due_count": len(due),
        "counter": f"{done_count}/{len(due)} done",
        # Every due Habit Done (and at least one due): the page celebrates when this turns true.
        "all_done": bool(due) and done_count == len(due),
        "empty": not due and not not_due,
        # The CLI's "No Habits yet. Add one with: habit add NAME", minus the command: the app offers a button.
        "empty_message": "No Habits yet.",
    }


def report_card(session: Session, line: ReportLine) -> dict:
    """One Habit's card: its Daily Report line, worded as the CLI words it, and its looks."""
    habit_id = session.habit_id(line.name)
    look = look_of(session.storage, habit_id, line.name)
    return {
        "id": habit_id,
        "name": line.name,
        "done": line.done,
        "measured": line.unit is not None,
        "progress": progress_text(line),
        "streak": streak_text(line),
        "streak_count": line.streak,
        "goal_fraction": _goal_fraction(line),
        "total": line.total,
        "goal": line.daily_goal,
        "unit": line.unit,
        "colour": look.colour,
        "gem": look.gem,
        "icon": look.icon,
        "emoji": look.emoji,
    }


def _goal_fraction(line: ReportLine) -> float | None:
    """How far the Day's Entries are towards the Daily goal, 0 to 1; None without a goal."""
    if line.daily_goal is None:
        return None
    return min(1, line.total / line.daily_goal)


def _heading(day: date) -> str:
    """The header's date, such as "Sunday 6 Dec"."""
    return f"{day:%A} {day.day} {day:%b}"
