"""The JSON API's routes, one module per feature, each with its own `routes` table.

- report: GET /api/report (the Daily Report; History adds ?day=)
- checkins: POST /api/checkin, POST /api/uncheck
- entries: POST /api/entries, GET /api/entries, DELETE /api/entries/<id>
- habits: GET/POST /api/habits, POST /api/habits/describe, GET /api/looks, PATCH/DELETE /api/habits/<id>, archive and restore
- history: GET /api/week (the History tab's week strip: Done and due counts per Day)
- stats: GET /api/habits/<id>/stats (the Habit detail screen's Streaks, completion rate and heatmap)

Add a route by decorating a handler in its feature's module; nothing here changes.
"""

from habit_tracker.web.routes import checkins, entries, habits, history, report, stats

ROUTE_TABLES = (report.routes, checkins.routes, entries.routes, habits.routes, history.routes, stats.routes)
