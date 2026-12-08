"""The published site runs the same WSGI app inside the visitor's browser (Pyodide).

`in_browser.handle(app, method, path, body)` is the one call the page's JavaScript makes: it
addresses the request as the page's own same-origin JSON requests are, so the app's guards stay on,
and answers `(status, json_text)`.
"""

import json
from datetime import datetime

from habit_tracker.web.api import make_app
from habit_tracker.web.in_browser import handle


def _app(tmp_path):
    return make_app(tmp_path / "habits.db", lambda: datetime(2027, 1, 4, 9, 0))


def test_reads_the_daily_report(tmp_path):
    status, text = handle(_app(tmp_path), "GET", "/api/report", None)

    assert status == 200
    assert json.loads(text)["empty"] is True


def test_adds_a_habit_and_checks_it_in(tmp_path):
    app = _app(tmp_path)

    status, text = handle(app, "POST", "/api/habits", json.dumps({"name": "Read", "schedule": "EVERY_DAY"}))
    assert status == 201, text
    habit_id = next(row["id"] for row in json.loads(handle(app, "GET", "/api/habits", None)[1])["active"])

    status, _ = handle(app, "POST", "/api/checkin", json.dumps({"habit_id": habit_id}))
    assert status == 200

    report = json.loads(handle(app, "GET", "/api/report", None)[1])
    assert report["done_count"] == 1


def test_a_query_string_reaches_the_app(tmp_path):
    status, text = handle(_app(tmp_path), "GET", "/api/month?month=2027-01", None)

    assert status == 200
    assert json.loads(text)["month"] == "2027-01"


def test_refusals_keep_the_domains_message(tmp_path):
    status, text = handle(_app(tmp_path), "POST", "/api/habits", json.dumps({"name": "  ", "schedule": "EVERY_DAY"}))

    assert status == 400
    assert json.loads(text)["error"]


def test_an_unknown_path_is_a_json_404(tmp_path):
    status, text = handle(_app(tmp_path), "GET", "/api/nothing-here", None)

    assert status == 404
    assert "error" in json.loads(text)
