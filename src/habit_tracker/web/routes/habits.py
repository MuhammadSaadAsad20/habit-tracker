"""Habits: GET/POST /api/habits and GET /api/looks (ticket 04); PATCH/DELETE /api/habits/<name>, archive, restore (ticket 05).

POST /api/habits takes the add sheet as entered:

    {"name": "Read", "schedule": "EVERY_DAY" | "ON_THESE_WEEKDAYS" | "WEEKLY_TARGET",
     "weekdays": [0, 2, 4], "weekly_target": 3, "unit": "pages", "daily_goal": 20,
     "colour": "#3B6CF6", "emoji": "📚"}

Only the chosen Schedule's setting is used; the Daily goal only with a Unit; colour
and emoji may be left out (see looks.chosen_look).
"""

from habit_tracker.domain import KEEP, HabitError
from habit_tracker.schedule import ScheduleChoice, chosen_schedule, describe
from habit_tracker.storage import Settings
from habit_tracker.web.http import Context, Reply, Request, Routes, Session
from habit_tracker.web.looks import chosen_look, look_of, picker_choices

routes = Routes()


@routes.get("/api/habits")
def list_habits(request: Request, context: Context):
    """Every Habit, described as `habit list` describes it: active ones, then Archived ones apart."""
    with context.open() as session:
        rows = [(row(session, name, settings), archived)
                for name, settings, archived in session.tracker.habit_settings(context.today())]
    return {
        "active": [habit for habit, archived in rows if not archived],
        "archived": [habit for habit, archived in rows if archived],
    }


@routes.get("/api/looks")
def looks(request: Request, context: Context):
    """What the pickers offer; ?name= puts the emojis that suit that name first."""
    return picker_choices(request.query.get("name", ""))


@routes.post("/api/habits")
def add_habit(request: Request, context: Context):
    body = request.body if isinstance(request.body, dict) else {}
    name = _text(body.get("name"))
    colour, emoji = chosen_look(name, body.get("colour"), body.get("emoji"))
    choice = _schedule_choice(body.get("schedule"))
    target = _weekly_target(body.get("weekly_target")) if choice is ScheduleChoice.WEEKLY_TARGET else None
    weekdays, target = chosen_schedule(choice, _weekdays(body.get("weekdays")), target)
    unit = _text(body.get("unit")) or None
    goal = _daily_goal(body.get("daily_goal")) if unit else None  # The sheet enables the goal only with a Unit.
    with context.open() as session:
        message = session.tracker.add_habit(name, context.today(), weekdays, unit, goal, target)
        if colour or emoji:
            session.storage.set_look(session.storage.find_habit(name).id, colour, emoji)
    return Reply(201, {"message": message})


@routes.patch("/api/habits/<name>")
def edit_habit(request: Request, context: Context):
    """Change what the edit sheet sent; a field left out stays as it is."""
    body = request.body if isinstance(request.body, dict) else {}
    today = context.today()
    rename = _text(body["name"]) if "name" in body else None
    weekdays, target = _edited_schedule(body)
    unit = (_text(body["unit"]) or None) if "unit" in body else KEEP
    # As on the add sheet, the Daily goal goes with a Unit: removing the Unit drops it.
    goal = _daily_goal(body["daily_goal"]) if "daily_goal" in body and unit is not None else KEEP
    colour, emoji = chosen_look("", body.get("colour"), body.get("emoji"))  # None: keep it.
    with context.open() as session:
        habit_id = session.storage.find_habit(session.tracker.habit_name(request.params["name"])).id
        message = session.tracker.edit(
            request.params["name"], today, weekdays=weekdays, weekly_target=target,
            unit=unit, daily_goal=goal, rename=rename,
        )
        name = session.tracker.habit_name(rename or request.params["name"])
        if _restyle(session, habit_id, colour, emoji) and message.startswith("Nothing to change"):
            message = f"Updated {name}."
        return {"message": message, "habit": _row_named(session, name, today)}


def _restyle(session: Session, habit_id: int, colour: str | None, emoji: str | None) -> bool:
    """Keep a newly picked colour or emoji; True if the card looks different now."""
    before = look_of(session.storage, habit_id)
    after = (colour or before.colour, emoji or before.emoji)
    if after == tuple(before):
        return False
    chosen_colour, chosen_emoji = session.storage.chosen_look(habit_id)
    session.storage.set_look(habit_id, colour or chosen_colour, emoji or chosen_emoji)
    return True


@routes.post("/api/habits/<name>/archive")
def archive_habit(request: Request, context: Context):
    with context.open() as session:
        return {"message": session.tracker.archive(request.params["name"], context.today())}


@routes.post("/api/habits/<name>/restore")
def restore_habit(request: Request, context: Context):
    with context.open() as session:
        return {"message": session.tracker.restore(request.params["name"], context.today())}


@routes.delete("/api/habits/<name>")
def delete_habit(request: Request, context: Context):
    """Delete a Habit, its history and its looks, if `confirmation` is its name typed out."""
    body = request.body if isinstance(request.body, dict) else {}
    confirmation = body.get("confirmation")
    with context.open() as session:
        message = session.tracker.delete(
            request.params["name"], confirmation if isinstance(confirmation, str) else ""
        )
    return {"message": message}


def _edited_schedule(body: dict) -> tuple[set[int] | None, int | None]:
    """The Weekdays or Weekly target to give Tracker.edit; (None, None) keeps the Schedule."""
    if "schedule" not in body:
        return None, None
    choice = _schedule_choice(body["schedule"])
    if choice is ScheduleChoice.WEEKLY_TARGET:
        return None, _weekly_target(body.get("weekly_target"))
    if choice is ScheduleChoice.EVERY_DAY:
        return set(range(7)), None
    weekdays = _weekdays(body.get("weekdays"))
    if not weekdays:
        raise HabitError("Pick at least one day of the week.")
    return weekdays, None


def _row_named(session: Session, name: str, today) -> dict:
    """The Habit's row as GET /api/habits lists it, settings as of today."""
    stored = session.tracker.habit_name(name)
    settings = next(s for n, s, _ in session.tracker.habit_settings(today) if n == stored)
    return row(session, stored, settings)


def row(session: Session, name: str, settings: Settings) -> dict:
    """One Habit as the Habits tab lists it, with what an edit sheet needs to start from."""
    habit = session.storage.find_habit(name)
    look = look_of(session.storage, habit.id)
    return {
        "name": name,
        "description": describe(settings),
        "colour": look.colour,
        "emoji": look.emoji,
        "schedule": _schedule_of(settings).name,
        "weekdays": [int(day) for day in settings.weekdays],
        "weekly_target": settings.weekly_target,
        "unit": settings.unit,
        "daily_goal": settings.daily_goal,
    }


def _schedule_of(settings: Settings) -> ScheduleChoice:
    if settings.is_weekly:
        return ScheduleChoice.WEEKLY_TARGET
    return ScheduleChoice.EVERY_DAY if settings.is_daily else ScheduleChoice.ON_THESE_WEEKDAYS


def _text(value) -> str:
    return value.strip() if isinstance(value, str) else ""


def _schedule_choice(value) -> ScheduleChoice:
    try:
        return ScheduleChoice[value or "EVERY_DAY"]
    except (KeyError, TypeError):
        raise HabitError("Pick a Schedule: every day, on these weekdays or N days a week.") from None


def _weekdays(value) -> set[int]:
    """The ticked day chips, 0 (Mon) to 6 (Sun); anything else counts as none ticked."""
    if not isinstance(value, list):
        return set()
    return {day for day in value if isinstance(day, int) and not isinstance(day, bool) and 0 <= day <= 6}


def _weekly_target(value) -> int:
    """The stepper's number; anything that isn't a whole number gets the domain's range message."""
    if isinstance(value, bool):
        value = None
    try:
        return int(value)
    except (TypeError, ValueError):
        raise HabitError("A Weekly target must be between 1 and 7.") from None


def _daily_goal(value) -> float | None:
    """The Daily goal as a number, or None when left blank; text that isn't one gets the goal message."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        raise HabitError("A Daily goal must be a number greater than zero.") from None
