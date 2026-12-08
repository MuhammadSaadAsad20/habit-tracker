"""Habits: GET/POST /api/habits and GET /api/looks; PATCH/DELETE /api/habits/<id>, archive, restore.

Habits are addressed by id in URLs, so any name (one with a "/" too) works; an
unknown id is a 404 `{"error": "No such Habit."}`. List rows carry `id`.

POST /api/habits takes the add sheet as entered:

    {"name": "Read", "schedule": "EVERY_DAY" | "ON_THESE_WEEKDAYS" | "WEEKLY_TARGET",
     "weekdays": [0, 2, 4], "weekly_target": 3, "unit": "pages", "daily_goal": 20,
     "colour": "#60A5FA", "icon": "book-open", "emoji": "📚"}

Only the chosen Schedule's setting is used; the Daily goal only with a Unit; colour,
icon and emoji may be left out for automatic ones (see looks). POST /api/habits/describe
takes the same form and answers 200 `{"description", "problem"}`: the line the Habit
list would describe it with, or why it can't yet, so the sheet's preview stays quiet.
"""

import math

from habit_tracker import form_values
from habit_tracker.domain import DAILY_GOAL_MUST_BE_POSITIVE, KEEP, PICK_A_WEEKDAY, WEEKLY_TARGET_RANGE, HabitError
from habit_tracker.schedule import ScheduleChoice, chosen_schedule, describe, edited_schedule
from habit_tracker.storage import ALL_WEEKDAYS, Settings
from habit_tracker.web.http import Context, Reply, Request, Routes, Session
from habit_tracker.web.looks import edited_look, look_of, picked_look, picker_choices, restyle
from habit_tracker.web.wording import for_the_app

routes = Routes()


@routes.get("/api/habits")
def list_habits(request: Request, context: Context):
    """Every Habit, described as `habit list` describes it: active ones, then Archived ones apart."""
    with context.open() as session:
        rows = [(habit_row(session, name, settings), archived)
                for name, settings, archived in session.tracker.habit_settings(context.today())]
    return {
        "active": [habit for habit, archived in rows if not archived],
        "archived": [habit for habit, archived in rows if archived],
    }


@routes.get("/api/looks")
def looks(request: Request, context: Context):
    """What the pickers offer: gems, icons and emojis, with what suits ?name=."""
    return picker_choices(request.query.get("name", ""))


@routes.post("/api/habits")
def add_habit(request: Request, context: Context):
    body = request.body
    name = _text(body.get("name"))
    look = picked_look(body)
    weekdays, target = chosen_schedule(*_schedule_sent(body))
    unit, goal = _unit_and_goal(body)
    with context.open() as session:
        message = session.tracker.add_habit(name, context.today(), weekdays, unit, goal, target)
        restyle(session.storage, session.habit_id(name), look)
    return Reply(201, {"message": message})


@routes.post("/api/habits/describe")
def describe_form(request: Request, context: Context):
    """The add or edit sheet's settings described as the Habit list will describe them.

    Always 200, so the preview stays quiet while you type: `{"description", "problem"}`,
    with the description null and the problem worded as the domain words it when the
    form isn't valid yet."""
    body = request.body
    try:
        weekdays, target = chosen_schedule(*_schedule_sent(body))
        unit, goal = _unit_and_goal(body)
        # The domain's rules, worded as it words them; nothing is added here to check them.
        if weekdays is not None and not weekdays:
            raise HabitError(PICK_A_WEEKDAY)
        if target is not None and not 1 <= target <= 7:
            raise HabitError(WEEKLY_TARGET_RANGE)
        if goal is not None and not (math.isfinite(goal) and goal > 0):
            raise HabitError(DAILY_GOAL_MUST_BE_POSITIVE)
    except HabitError as problem:
        return {"description": None, "problem": str(problem)}
    days = ALL_WEEKDAYS if weekdays is None else "".join(str(day) for day in sorted(weekdays))
    return {"description": describe(Settings(days, unit, goal, target)), "problem": None}


@routes.patch("/api/habits/<habit_id>")
def edit_habit(request: Request, context: Context):
    """Change what the edit sheet sent; a field left out stays as it is, and a colour, icon or
    emoji sent as null goes back to automatic."""
    body = request.body
    today = context.today()
    rename = _text(body["name"]) if "name" in body else None
    weekdays, target = edited_schedule(*_schedule_sent(body)) if "schedule" in body else (None, None)
    unit = (_text(body["unit"]) or None) if "unit" in body else KEEP
    # As on the add sheet, the Daily goal goes with a Unit: removing the Unit drops it.
    goal = form_values.daily_goal(body["daily_goal"]) if "daily_goal" in body and unit is not None else KEEP
    with context.open() as session:
        habit_id, old_name = session.habit_at(request.params["habit_id"])
        look = edited_look(session.storage.chosen_look(habit_id), body)
        settings_before = session.storage.settings_on(habit_id, today)
        message = session.tracker.edit(
            old_name, today, weekdays=weekdays, weekly_target=target,
            unit=unit, daily_goal=goal, rename=rename,
        )
        name = session.storage.habit_by_id(habit_id).name
        domain_changed = name != old_name or session.storage.settings_on(habit_id, today) != settings_before
        if restyle(session.storage, habit_id, look) and not domain_changed:
            message = f"Updated {name}"  # Only the looks changed: the domain said there was nothing to change.
        return {"message": for_the_app(message, today), "habit": _row_named(session, name, today)}


@routes.post("/api/habits/<habit_id>/archive")
def archive_habit(request: Request, context: Context):
    with context.open() as session:
        habit = session.habit_at(request.params["habit_id"])
        return {"message": session.tracker.archive(habit.name, context.today())}


@routes.post("/api/habits/<habit_id>/restore")
def restore_habit(request: Request, context: Context):
    with context.open() as session:
        habit = session.habit_at(request.params["habit_id"])
        return {"message": session.tracker.restore(habit.name, context.today())}


@routes.delete("/api/habits/<habit_id>")
def delete_habit(request: Request, context: Context):
    """Delete a Habit, its history and its looks, if `confirmation` is its name typed out."""
    confirmation = request.body.get("confirmation")
    with context.open() as session:
        habit = session.habit_at(request.params["habit_id"])
        message = session.tracker.delete(habit.name, confirmation if isinstance(confirmation, str) else "")
    return {"message": message}


def _row_named(session: Session, name: str, today) -> dict:
    """The Habit's row as GET /api/habits lists it, settings as of today."""
    stored = session.tracker.habit_name(name)
    settings = next(s for n, s, _ in session.tracker.habit_settings(today) if n == stored)
    return habit_row(session, stored, settings)


def habit_row(session: Session, name: str, settings: Settings) -> dict:
    """One Habit as the Habits tab lists it, with what an edit sheet needs to start from:
    its settings, its looks, and which looks were chosen (null for each left automatic)."""
    habit_id = session.habit_id(name)
    look = look_of(session.storage, habit_id, name)
    chosen = session.storage.chosen_look(habit_id)
    return {
        "id": habit_id,
        "name": name,
        "description": describe(settings),
        "colour": look.colour,
        "gem": look.gem,
        "icon": look.icon,
        "emoji": look.emoji,
        "chosen_colour": chosen.colour,
        "chosen_icon": chosen.icon,
        "chosen_emoji": chosen.emoji,
        "schedule": ScheduleChoice.of(settings).name,
        "weekdays": [int(day) for day in settings.weekdays],
        "weekly_target": settings.weekly_target,
        "unit": settings.unit,
        "daily_goal": settings.daily_goal,
    }


def _text(value) -> str:
    return value.strip() if isinstance(value, str) else ""


def _schedule_sent(body: dict) -> tuple[ScheduleChoice, set[int], int | None]:
    """The sheet's Schedule choice, ticked day chips and (for N days a week only) Weekly target."""
    choice = _schedule_choice(body.get("schedule"))
    target = form_values.weekly_target(body.get("weekly_target")) if choice is ScheduleChoice.WEEKLY_TARGET else None
    return choice, _weekdays(body.get("weekdays")), target


def _unit_and_goal(body: dict) -> tuple[str | None, float | None]:
    """The Unit, and the Daily goal only with one (the sheet enables the goal only with a Unit)."""
    unit = _text(body.get("unit")) or None
    return unit, form_values.daily_goal(body.get("daily_goal")) if unit else None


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
