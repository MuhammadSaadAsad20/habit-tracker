"""Entries: POST /api/entries, GET /api/entries?habit_id=&day=, DELETE /api/entries/<id> (ticket 03).

POST takes `{"habit_id", "amount"}` (plus `day` from Insights) and answers
`{"entry_id", "message", "report"}`: the Day's refreshed report rides along,
as with check-ins, so the page knows from `all_done` whether to celebrate. Messages are in
app wording ("Recorded 12 pages for Read · today", "Removed 15 pages from Read").

DELETE also answers `restore`: the body to POST back for the toast's Undo, which puts the Entry
back on its own Habit and Day at its own time (`time` is "HH:MM", or null for an Entry without one).
"""

from datetime import datetime, time

from habit_tracker import form_values
from habit_tracker.domain import HabitError
from habit_tracker.web.http import Context, Request, Routes, parse_id
from habit_tracker.web.routes.report import report_for
from habit_tracker.web.wording import entry_recorded, entry_removed, friendly_day

routes = Routes()


@routes.post("/api/entries")
def record_entry(request: Request, context: Context):
    """Record an Entry of `amount` for the Habit `habit_id` names: today at the current time, or on
    a past `day` with no time, as `habit log --day` does. A `time` key (Undo's restore) sets the time instead."""
    body = request.body
    now = context.now()
    day = context.day(body.get("day"))
    if "time" in body:
        at = _time(body["time"])
    else:
        at = now.time() if day == now.date() else None
    amount = form_values.amount(body.get("amount"))
    with context.open() as session:
        habit = session.habit_sent(body.get("habit_id"))
        recorded = session.tracker.record_entry(habit.name, amount, day, at, now.date())
        entry = session.tracker.entry(recorded.entry_id)
    message = entry_recorded(amount, entry.unit, entry.habit_name, day, now.date())
    return {"entry_id": entry.entry_id, "message": message, "report": report_for(day, context)}


@routes.get("/api/entries")
def list_entries(request: Request, context: Context):
    """A Habit's Entries on a Day (today unless `day` is given), earliest first."""
    day = context.day(request.query.get("day"))
    with context.open() as session:
        habit = session.habit_sent(request.query.get("habit_id"))
        found = session.tracker.day_entries(habit.name, day)
    unit = f" {found.unit}" if found.unit else ""
    return {
        "habit": found.habit_name,
        "habit_id": habit.id,
        "day": day.isoformat(),
        "day_label": friendly_day(day, context.today()),
        "unit": found.unit,
        "entries": [
            {"id": row.entry_id, "time": row.time, "amount": row.quantity, "text": f"{row.quantity:g}{unit}"}
            for row in found.rows
        ],
    }


@routes.delete("/api/entries/<entry_id>")
def remove_entry(request: Request, context: Context):
    """Remove an Entry by its id: the toast's Undo and the Entries sheet's remove button."""
    entry_id = parse_id(request.params["entry_id"])
    with context.open() as session:
        found = session.tracker.entry(entry_id) if entry_id is not None else None
        if found is None:
            raise HabitError("That Entry was already removed.")
        session.tracker.remove_entry(entry_id)
    return {
        "message": entry_removed(found.quantity, found.unit, found.habit_name),
        "restore": {"habit_id": found.habit_id, "amount": found.quantity, "day": found.day.isoformat(),
                    "time": found.time},
    }


def _time(value) -> time | None:
    """An Entry's time from "HH:MM", or None for an Entry without one."""
    if value is None:
        return None
    try:
        return datetime.strptime(str(value), "%H:%M").time()
    except ValueError:
        raise HabitError(f"{value!r} is not a time; use HH:MM.") from None
