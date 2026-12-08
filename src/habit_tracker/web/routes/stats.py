"""Habit detail stats: GET /api/habits/<id>/stats (premium ticket 05).

Computed from the domain's rules (Done, due, Archived), so they agree with the Daily Report:

    {"streak": {"current": 4, "best": 9, "in_weeks": false},
     "completion": {"done": 24, "due": 30, "rate": 0.8, "in_weeks": false},
                   # the last 30 due Days (rate null with none); for a Weekly target, in_weeks is true
                   # and done/due are Weeks met out of the last 4 Weeks judged
     "heatmap": {"start": "2026-09-14", "end": "2026-12-06", "today": "2026-12-02",
                 "days": [{"day": "2026-09-14", "status": "done", "label": "Mon 14 Sep: Done"}, ...]}}

The heatmap is 12 Weeks, Monday to Sunday, ending with this Week (84 Days, oldest first).
Each Day's status is one of: done, partial, missed, open, not_due, archived, before, future.
An unknown id is a 404 `{"error": "No such Habit."}`.
"""

from datetime import date, timedelta

from habit_tracker.web.http import Context, Request, Routes
from habit_tracker.web.wording import friendly_day

routes = Routes()

COMPLETION_DAYS = 30
"""The completion rate covers this many of the latest due Days."""

COMPLETION_WEEKS = 4
"""For a Weekly target it covers this many of the latest Weeks instead (about the same 30 Days):
a rate of Days would read low, since a Weekly target leaves Days undone by design."""

HEATMAP_WEEKS = 12

STATUS_WORDS = {
    "done": "Done",
    "partial": "Partly done",
    "missed": "Missed",
    "open": "Not done yet",
    "not_due": "Not due",
    "archived": "Archived",
    "before": "Before it started",
    "future": "Still to come",
}


@routes.get("/api/habits/<habit_id>/stats")
def habit_stats(request: Request, context: Context):
    today = context.today()
    monday = today - timedelta(days=today.weekday(), weeks=HEATMAP_WEEKS - 1)
    days = [monday + timedelta(days=offset) for offset in range(HEATMAP_WEEKS * 7)]
    with context.open() as session:
        habit = session.habit_at(request.params["habit_id"])
        tracker = session.tracker
        settings = session.storage.settings_on(habit.id, today)
        streak = {
            "current": tracker.current_streak(habit.name, today),
            "best": tracker.best_streak(habit.name, today),
            "in_weeks": settings.is_weekly,
        }
        if settings.is_weekly:
            done, due = tracker.recent_weeks_met(habit.name, today, COMPLETION_WEEKS)
        else:
            done, due = tracker.recent_completion(habit.name, today, COMPLETION_DAYS)
        heatmap_days = [_heatmap_day(day, tracker.day_status(habit.name, day, today)) for day in days]
    return {
        "streak": streak,
        "completion": {"done": done, "due": due, "rate": done / due if due else None, "in_weeks": settings.is_weekly},
        "heatmap": {
            "start": days[0].isoformat(),
            "end": days[-1].isoformat(),
            "today": today.isoformat(),
            "days": heatmap_days,
        },
    }


def _heatmap_day(day: date, status: str) -> dict:
    return {"day": day.isoformat(), "status": status, "label": f"{friendly_day(day)}: {STATUS_WORDS[status]}"}
