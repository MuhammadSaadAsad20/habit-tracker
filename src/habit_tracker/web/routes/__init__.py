"""The JSON API's routes, one module per feature, each with its own `routes` table.

- report: GET /api/report (the Daily Report; History adds ?day=)
- checkins: POST /api/checkin, POST /api/uncheck
- entries: POST /api/entries, GET /api/entries, DELETE /api/entries/<id>
- habits: GET/POST /api/habits, PATCH/DELETE /api/habits/<name>, archive and restore

Add a route by decorating a handler in its feature's module; nothing here changes.
"""

from habit_tracker.web.routes import checkins, entries, habits, report

ROUTE_TABLES = (report.routes, checkins.routes, entries.routes, habits.routes)
