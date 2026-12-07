"""History: GET /api/week?day= (ticket 06), the week strip: each Day's Done and due counts.

The History tab's past-Day report and backfilling reuse /api/report, /api/checkin,
/api/uncheck and /api/entries with a `day`.
"""

from datetime import date, timedelta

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


def _day_counts(session: Session, day: date, today: date) -> dict:
    """One Day in the week strip: how many due Habits were Done out of how many were due."""
    future = day > today
    done = due = None
    if not future:
        report = session.tracker.daily_report(day, today)
        due = len(report.due)
        done = sum(line.done for line in report.due)
    return {
        "day": day.isoformat(),
        "letter": f"{day:%a}"[0],
        "number": day.day,
        "done": done,
        "due": due,
        "future": future,
        "is_today": day == today,
    }


def _label(start: date, end: date) -> str:
    """The Week's dates, such as "4 – 10 Jan" or "28 Dec – 3 Jan"."""
    if start.month == end.month:
        return f"{start.day} – {end.day} {end:%b}"
    return f"{start.day} {start:%b} – {end.day} {end:%b}"
