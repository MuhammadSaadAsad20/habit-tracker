"""Check-ins: POST /api/checkin and POST /api/uncheck (ticket 02).

Both take `{"habit": name}`, act on today and answer `{"message", "report"}`:
the domain's message and today's refreshed report, so the page redraws in one trip.
"""

from habit_tracker.domain import HabitError
from habit_tracker.web.http import Context, Request, Routes
from habit_tracker.web.routes.report import get_report

routes = Routes()


@routes.post("/api/checkin")
def check_in(request: Request, context: Context):
    today = context.today()
    with context.open() as session:
        message = session.tracker.check_in(_habit(request), today, today)
    return {"message": message, "report": get_report(request, context)}


@routes.post("/api/uncheck")
def uncheck(request: Request, context: Context):
    with context.open() as session:
        message = session.tracker.uncheck(_habit(request), context.today())
    return {"message": message, "report": get_report(request, context)}


def _habit(request: Request) -> str:
    """The Habit's name from the body; the domain checks it exists."""
    name = request.body.get("habit") if isinstance(request.body, dict) else None
    if not isinstance(name, str):
        raise HabitError("Say which Habit: send {\"habit\": name}.")
    return name
