"""Entries: POST /api/entries, GET /api/entries?habit=&day=, DELETE /api/entries/<id> (ticket 03).

POST answers `{"entry_id", "message", "report"}`: the Day's refreshed report rides along,
as with check-ins, so the page knows from `all_done` whether to celebrate.
"""

import math

from habit_tracker.domain import HabitError
from habit_tracker.web.http import Context, Request, Routes
from habit_tracker.web.routes.report import report_for

routes = Routes()


@routes.post("/api/entries")
def record_entry(request: Request, context: Context):
    """Record an Entry of `amount` for `habit`: today at the current time, or on a past `day`
    with no time, as `habit log --day` does."""
    body = request.body or {}
    now = context.now()
    day = context.day(body.get("day"))
    at = now.time() if day == now.date() else None
    with context.open() as session:
        entry = session.tracker.record_entry(
            str(body.get("habit", "")), _amount(body.get("amount")), day, at, now.date()
        )
    return {"entry_id": entry.entry_id, "message": entry.message, "report": report_for(day, context)}


@routes.get("/api/entries")
def list_entries(request: Request, context: Context):
    """A Habit's Entries on a Day (today unless `day` is given), earliest first."""
    day = context.day(request.query.get("day"))
    with context.open() as session:
        found = session.tracker.day_entries(request.query.get("habit", ""), day)
    unit = f" {found.unit}" if found.unit else ""
    return {
        "habit": found.habit_name,
        "day": day.isoformat(),
        "unit": found.unit,
        "entries": [
            {"id": entry_id, "time": at, "amount": quantity, "text": f"{quantity:g}{unit}"}
            for entry_id, at, quantity in found.rows
        ],
    }


@routes.delete("/api/entries/<entry_id>")
def remove_entry(request: Request, context: Context):
    """Remove an Entry by its id: the toast's Undo and the Entries sheet's remove button."""
    text = request.params["entry_id"]
    if not text.isdigit():
        raise HabitError(f"No Entry #{text}.")
    with context.open() as session:
        return {"message": session.tracker.remove_entry(int(text))}


def _amount(value) -> float:
    """The amount as a number; anything that isn't one becomes NaN, which the Tracker refuses."""
    if isinstance(value, bool):
        return math.nan
    try:
        return float(value)
    except (TypeError, ValueError):
        return math.nan
