"""Check-ins: POST /api/checkin and POST /api/uncheck (ticket 02).

Both take `{"habit": name}`, plus `"day": "YYYY-MM-DD"` from History (today without one),
and answer `{"message", "report"}`: the domain's message in app wording ("Gym done · today")
and that Day's refreshed report, so the page redraws in one trip.
"""

from habit_tracker.domain import HabitError
from habit_tracker.web.http import Context, Request, Routes
from habit_tracker.web.routes.report import report_for
from habit_tracker.web.wording import for_the_app

routes = Routes()


@routes.post("/api/checkin")
def check_in(request: Request, context: Context):
    day = _day(request, context)
    with context.open() as session:
        message = session.tracker.check_in(_habit(request), day, context.today())
    return {"message": for_the_app(message, context.today()), "report": report_for(day, context)}


@routes.post("/api/uncheck")
def uncheck(request: Request, context: Context):
    day = _day(request, context)
    with context.open() as session:
        message = session.tracker.uncheck(_habit(request), day)
    return {"message": for_the_app(message, context.today()), "report": report_for(day, context)}


def _day(request: Request, context: Context):
    """The body's `day`, or today."""
    return context.day(request.body.get("day") if isinstance(request.body, dict) else None)


def _habit(request: Request) -> str:
    """The Habit's name from the body; the domain checks it exists."""
    name = request.body.get("habit") if isinstance(request.body, dict) else None
    if not isinstance(name, str):
        raise HabitError("Say which Habit: send {\"habit\": name}.")
    return name
