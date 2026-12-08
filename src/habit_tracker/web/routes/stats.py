"""Habit detail stats: GET /api/habits/<id>/stats (premium ticket 05).

Computed from the domain's rules (Done, due, Archived), so they agree with the Daily Report.
"""

from habit_tracker.web.http import Context, Request, Routes

routes = Routes()


@routes.get("/api/habits/<habit_id>/stats")
def habit_stats(request: Request, context: Context):
    today = context.today()
    with context.open() as session:
        habit = session.habit_at(request.params["habit_id"])
        settings = session.storage.settings_on(habit.id, today)
        streak = {
            "current": session.tracker.current_streak(habit.name, today),
            "best": session.tracker.best_streak(habit.name, today),
            "in_weeks": settings.is_weekly,
        }
    return {"streak": streak}
