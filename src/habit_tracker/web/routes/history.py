"""Insights (was History): each Day's Done and due counts, a month or a week at a time.

- GET /api/month?month=YYYY-MM: the month heatmap (this month without one).
- GET /api/week?day=: the week strip.

The Day view's report and backfilling reuse /api/report, /api/checkin,
/api/uncheck and /api/entries with a `day`.
"""

import calendar
from datetime import date, timedelta

from habit_tracker.domain import DayStatus, HabitError
from habit_tracker.web.http import Context, Request, Routes, Session

routes = Routes()


@routes.get("/api/week")
def get_week(request: Request, context: Context):
    """The Week (Monday to Sunday) holding `?day=` (this Week without one): per Day, how many
    due Habits were Done out of how many were due. Days after today have no counts."""
    today = context.today()
    day = context.day(request.query.get("day"))
    monday = day - timedelta(days=day.weekday())
    days = [monday + timedelta(days=offset) for offset in range(7)]
    with context.open() as session:
        session.tracker.daily_report(day, today)  # Refuses a future Day with the domain's message.
        day_counts = [_day_counts(session, each, today) for each in days]
    return {
        "start": monday.isoformat(),
        "end": days[-1].isoformat(),
        "today": today.isoformat(),
        "label": _label(monday, days[-1]),
        "has_next": days[-1] < today,
        "days": day_counts,
    }


@routes.get("/api/month")
def get_month(request: Request, context: Context):
    """The month `?month=` names (this month without one): per Day, how many due Habits were
    Done out of how many were due, and a status for the heatmap's shapes. Days after today
    have no counts; a month after this one is refused."""
    today = context.today()
    first = _parse_month(request.query.get("month")) if request.query.get("month") else today.replace(day=1)
    if first > today:
        raise HabitError(f"{first:%B %Y} is in the future.")
    length = calendar.monthrange(first.year, first.month)[1]
    days = [first + timedelta(days=offset) for offset in range(length)]
    last_of_previous = first - timedelta(days=1)
    next_first = days[-1] + timedelta(days=1)
    with context.open() as session:
        day_counts = [_day_counts(session, each, today) for each in days]
        had_habits_before = any(
            session.storage.settings_on(habit_id, last_of_previous) is not None
            for habit_id, _name in session.storage.habits())
    past = [counts for counts in day_counts if not counts["future"]]
    done = sum(counts["done"] for counts in past)
    due = sum(counts["due"] for counts in past)
    return {
        "month": f"{first:%Y-%m}",
        "label": f"{first:%B %Y}",
        "today": today.isoformat(),
        "first_weekday": first.weekday(),  # Monday is 0: the grid's blank cells before the 1st
        "previous": f"{last_of_previous:%Y-%m}" if had_habits_before else None,
        "next": f"{next_first:%Y-%m}" if next_first <= today else None,
        "totals": {
            "done": done,
            "due": due,
            "percent": round(100 * done / due) if due else None,
            "perfect_days": sum(counts["status"] is DayStatus.FULL for counts in past),
            "tracked_days": sum(bool(counts["due"]) for counts in past),
        },
        "days": day_counts,
    }


def _parse_month(text: str) -> date:
    """The first Day of a month named as YYYY-MM."""
    try:
        year, month = text.split("-")
        if len(year) != 4 or len(month) != 2:
            raise ValueError
        return date(int(year), int(month), 1)
    except ValueError:
        raise HabitError(f"{text!r} is not a month; use YYYY-MM.") from None


def _status(counts: dict) -> DayStatus:
    """The heatmap's shape for a Day: FULL, PARTIAL, NONE, NOTHING_DUE or FUTURE."""
    if counts["future"]:
        return DayStatus.FUTURE
    if not counts["due"]:
        return DayStatus.NOTHING_DUE
    if counts["done"] == counts["due"]:
        return DayStatus.FULL
    return DayStatus.PARTIAL if counts["done"] else DayStatus.NONE


def _day_counts(session: Session, day: date, today: date) -> dict:
    """One Day in the week strip or the month: how many due Habits were Done out of how many were due."""
    future = day > today
    done = due = None
    if not future:
        report = session.tracker.daily_report(day, today)
        due = len(report.due)
        done = sum(line.done for line in report.due)
    counts = {
        "day": day.isoformat(),
        "letter": f"{day:%a}"[0],
        "number": day.day,
        "done": done,
        "due": due,
        "future": future,
        "is_today": day == today,
    }
    counts["status"] = _status(counts)
    return counts


def _label(start: date, end: date) -> str:
    """The Week's dates, such as "4 – 10 Jan" or "28 Dec – 3 Jan"."""
    if start.month == end.month:
        return f"{start.day} – {end.day} {end:%b}"
    return f"{start.day} {start:%b} – {end.day} {end:%b}"
