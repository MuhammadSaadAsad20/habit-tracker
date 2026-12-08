"""Check-ins: POST /api/checkin and POST /api/uncheck (ticket 02).

Both take `{"habit_id": id}`, plus `"day": "YYYY-MM-DD"` from History (today without one),
and answer `{"message", "report"}`: the domain's message in app wording ("Gym done · today")
and that Day's refreshed report, so the page redraws in one trip.
"""

from habit_tracker.web.http import Context, Request, Routes
from habit_tracker.web.routes.report import report_for
from habit_tracker.web.wording import for_the_app

routes = Routes()


@routes.post("/api/checkin")
def check_in(request: Request, context: Context):
    day = context.day(request.body.get("day"))
    with context.open() as session:
        habit = session.habit_sent(request.body.get("habit_id"))
        message = session.tracker.check_in(habit.name, day, context.today())
    return {"message": for_the_app(message, context.today()), "report": report_for(day, context)}


@routes.post("/api/uncheck")
def uncheck(request: Request, context: Context):
    day = context.day(request.body.get("day"))
    with context.open() as session:
        habit = session.habit_sent(request.body.get("habit_id"))
        message = session.tracker.uncheck(habit.name, day)
    return {"message": for_the_app(message, context.today()), "report": report_for(day, context)}
