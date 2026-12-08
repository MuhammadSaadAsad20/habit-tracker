"""Habit detail stats: GET /api/habits/<id>/stats (premium ticket 05).

Computed from the domain's rules (Done, due, Archived), so they agree with the Daily Report:

    {"streak": {"current": 4, "best": 9, "in_weeks": false},
     "done_rate": {"done": 24, "due": 30, "rate": 0.8, "in_weeks": false},
                  # the last 30 due Days (rate null with none); for a Weekly target, in_weeks is true
                  # and done/due are Weeks met out of the last 4 Weeks judged
     "heatmap": {"start": "2026-09-14", "end": "2026-12-06", "today": "2026-12-02",
                 "days": [{"day": "2026-09-14", "status": "done", "label": "Mon 14 Sep: Done"}, ...]}}

The heatmap is 12 Weeks, Monday to Sunday, ending with this Week (84 Days, oldest first).
Each Day's status is one of: done, partial, missed, open, not_due, archived, before, future.
An unknown id is a 404 `{"error": "No such Habit."}`.
"""

from datetime import date, timedelta

from habit_tracker.domain import DayStatus
from habit_tracker.web.http import Context, Request, Routes
from habit_tracker.web.wording import friendly_day

routes = Routes()

DONE_RATE_DAYS = 30
"""The done rate covers this many of the latest due Days."""

DONE_RATE_WEEKS = 4
"""For a Weekly target it covers this many of the latest Weeks instead (about the same 30 Days):
a rate of Days would read low, since a Weekly target leaves Days undone by design."""

HEATMAP_WEEKS = 12

STATUS_WORDS = {
    DayStatus.DONE: "Done",
    DayStatus.PARTIAL: "Partly done",
    DayStatus.MISSED: "Missed",
    DayStatus.OPEN: "Not done yet",
    DayStatus.NOT_DUE: "Not due",
    DayStatus.ARCHIVED: "Archived",
    DayStatus.BEFORE: "Before it started",
    DayStatus.FUTURE: "Still to come",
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
            tally = tracker.recent_weeks_met(habit.name, today, DONE_RATE_WEEKS)
        else:
            tally = tracker.recent_done(habit.name, today, DONE_RATE_DAYS)
        heatmap_days = [_heatmap_day(day, tracker.day_status(habit.name, day, today)) for day in days]
    return {
        "streak": streak,
        "done_rate": {"done": tally.hit, "due": tally.out_of, "rate": tally.hit / tally.out_of if tally.out_of else None,
                      "in_weeks": settings.is_weekly},
        "heatmap": {
            "start": days[0].isoformat(),
            "end": days[-1].isoformat(),
            "today": today.isoformat(),
            "days": heatmap_days,
        },
    }


def _heatmap_day(day: date, status: DayStatus) -> dict:
    return {"day": day.isoformat(), "status": status, "label": f"{friendly_day(day)}: {STATUS_WORDS[status]}"}
