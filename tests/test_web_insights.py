"""Insights: GET /api/month, each Day of a month with how many due Habits were Done.

The Day view (#/day/<date>) backfills through /api/checkin, /api/uncheck and /api/entries
with a `day`; those rules are pinned in test_web_history.py and rechecked here as the
Day view words them.
"""

import re
from datetime import datetime

from web_helpers import cli, clock, db_path, habit_id, web  # noqa: F401  (pytest fixtures)

THURSDAY = datetime(2027, 1, 7, 9, 0)


def _counts(month, day):
    found = next(each for each in month["days"] if each["day"] == day)
    return (found["done"], found["due"], found["status"])


def test_each_days_done_and_due_counts_match_that_days_report(web, cli, clock):
    clock.now = datetime(2026, 12, 30, 9, 0)
    cli("add Meditate")
    cli("add Swim --days tue,wed")
    cli("checkin Meditate")
    cli("checkin Swim")
    clock.now = THURSDAY
    cli("checkin Meditate --day 2027-01-05")
    cli("checkin Swim --day 2027-01-06")

    month = web.get("/api/month?month=2027-01").json

    assert [day["day"] for day in month["days"]][:3] == ["2027-01-01", "2027-01-02", "2027-01-03"]
    assert len(month["days"]) == 31
    for day in ("2027-01-01", "2027-01-04", "2027-01-05", "2027-01-06", "2027-01-07"):
        report = web.get(f"/api/report?day={day}").json
        assert _counts(month, day)[:2] == (report["done_count"], report["due_count"]), day
    assert _counts(month, "2027-01-05") == (1, 2, "partial")
    assert _counts(month, "2027-01-06") == (1, 2, "partial")
    assert _counts(month, "2027-01-04") == (0, 1, "none")
    december = web.get("/api/month?month=2026-12").json
    assert _counts(december, "2026-12-30") == (2, 2, "full")
    assert _counts(december, "2026-12-29") == (0, 0, "nothing_due")


def test_days_after_today_have_no_counts(web, cli, clock):
    cli("add Meditate")
    clock.now = THURSDAY

    month = web.get("/api/month").json

    assert month["month"] == "2027-01"
    assert _counts(month, "2027-01-07") == (0, 1, "none")
    assert [d["is_today"] for d in month["days"]].index(True) == 6
    assert {_counts(month, f"2027-01-{n:02}") for n in range(8, 32)} == {(None, None, "future")}


def test_the_month_says_where_it_starts_and_whether_there_are_months_either_side(web, cli, clock):
    clock.now = datetime(2026, 11, 20, 9, 0)
    cli("add Meditate")
    clock.now = THURSDAY

    january = web.get("/api/month?month=2027-01").json
    november = web.get("/api/month?month=2026-11").json

    assert (january["label"], january["first_weekday"]) == ("January 2027", 4)  # 1 Jan 2027 is a Friday
    assert (january["previous"], january["next"]) == ("2026-12", None)
    assert (november["previous"], november["next"]) == (None, "2026-12")
    assert november["label"] == "November 2026"


def test_the_month_totals_done_out_of_due_and_perfect_days(web, cli, clock):
    clock.now = datetime(2026, 12, 30, 9, 0)
    cli("add Meditate")
    cli("add Read --unit pages --goal 10")
    cli("checkin Meditate")
    cli("log Read 10")
    clock.now = datetime(2026, 12, 31, 9, 0)
    cli("checkin Meditate")

    month = web.get("/api/month?month=2026-12").json

    assert "summary" not in month  # "Summary" is the glossary's avoided word for the Daily Report.
    assert month["totals"] == {"done": 3, "due": 4, "percent": 75, "perfect_days": 1, "tracked_days": 2}


def test_a_future_month_is_refused_in_app_wording(web):
    response = web.get("/api/month?month=2027-02")

    assert (response.status, response.json) == (400, {"error": "February 2027 is in the future."})


def test_a_month_that_is_not_a_month_is_refused(web):
    response = web.get("/api/month?month=2027-13")

    assert (response.status, response.json) == (400, {"error": "'2027-13' is not a month; use YYYY-MM."})


def test_backfilling_from_the_day_view_keeps_the_domains_rules_in_app_wording(web, cli, clock):
    clock.now = datetime(2027, 1, 5, 9, 0)
    cli("add Meditate")
    cli("add Read --unit pages")
    clock.now = THURSDAY

    before = web.post("/api/checkin", json={"habit_id": habit_id(web, "Meditate"), "day": "2027-01-04"})
    future = web.post("/api/entries", json={"habit_id": habit_id(web, "Read"), "amount": 3, "day": "2027-01-08"})
    done = web.post("/api/checkin", json={"habit_id": habit_id(web, "Meditate"), "day": "2027-01-06"})

    assert before.json == {"error": "Mon 4 Jan is before Meditate was created."}
    assert future.json == {"error": "Fri 8 Jan is in the future."}
    assert done.json["message"] == "Meditate done · yesterday"
    assert _counts(web.get("/api/month").json, "2027-01-06") == (1, 2, "partial")
    for message in (before.json["error"], future.json["error"], done.json["message"]):
        assert not re.search(r"\d{4}-\d{2}-\d{2}|#\d", message)


def test_the_week_strip_shows_the_same_status_as_the_month(web, cli, clock):
    cli("add Meditate")
    cli("checkin Meditate")
    clock.now = THURSDAY

    week = web.get("/api/week").json["days"]
    month = {day["day"]: day for day in web.get("/api/month").json["days"]}

    assert [day["status"] for day in week] == ["full", "none", "none", "none", "future", "future", "future"]
    assert all(day["status"] == month[day["day"]]["status"] for day in week)
