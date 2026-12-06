"""The History tab: a past Day's Daily Report, backfilling it, and the week strip's summary."""

from datetime import datetime

from web_helpers import cli, clock, db_path, web  # noqa: F401  (pytest fixtures)

THURSDAY = datetime(2027, 1, 7, 9, 0)


def _card(report, name):
    return next(row for row in report["due"] + report["not_due"] if row["name"] == name)


def test_a_past_days_report_matches_habit_report_for_that_day(web, cli, clock):
    cli("add Meditate")
    cli("add Read --unit pages --goal 20")
    cli("add Swim --days wed")
    cli("checkin Meditate")
    cli("log Read 12")
    clock.now = THURSDAY

    report = web.get("/api/report?day=2027-01-04").json

    assert cli("report --day 2027-01-04").splitlines() == [
        "Daily Report for 2027-01-04",
        "Due",
        "  [x] Meditate  streak 1 day",
        "  [ ] Read  12/20 pages  streak 0 days",
        "Not due",
        "  Swim",
    ]
    assert (report["day"], report["heading"], report["is_today"]) == ("2027-01-04", "Monday 4 Jan", False)
    assert [(row["name"], row["done"], row["progress"], row["streak"]) for row in report["due"]] == [
        ("Meditate", True, "", "streak 1 day"),
        ("Read", False, "12/20 pages", "streak 0 days"),
    ]
    assert [row["name"] for row in report["not_due"]] == ["Swim"]
    assert report["counter"] == "1/2 done"


def test_todays_report_says_it_is_today(web, cli):
    cli("add Meditate")

    assert web.get("/api/report").json["is_today"] is True
    assert web.get("/api/report?day=2027-01-04").json["is_today"] is True


def test_a_future_days_report_is_refused(web, cli):
    response = web.get("/api/report?day=2027-01-05")

    assert (response.status, response.json) == (400, {"error": "2027-01-05 is in the future."})


def test_a_day_that_is_not_a_date_is_refused(web):
    response = web.get("/api/report?day=yesterday")

    assert (response.status, response.json) == (400, {"error": "'yesterday' is not a date; use YYYY-MM-DD."})


def test_checking_in_on_a_past_day_records_it_on_that_day(web, cli, clock):
    cli("add Meditate")
    clock.now = THURSDAY

    response = web.post("/api/checkin", json={"habit": "Meditate", "day": "2027-01-05"})

    assert response.status == 200
    assert response.json["message"] == "Checked in Meditate on 2027-01-05."
    assert response.json["report"]["day"] == "2027-01-05"
    assert _card(response.json["report"], "Meditate")["done"] is True
    assert "[x] Meditate" in cli("report --day 2027-01-05")
    assert "[ ] Meditate" in cli("report")


def test_unchecking_a_past_day_removes_that_days_check_in(web, cli, clock):
    cli("add Meditate")
    cli("checkin Meditate")
    clock.now = THURSDAY

    response = web.post("/api/uncheck", json={"habit": "Meditate", "day": "2027-01-04"})

    assert response.json["message"] == "Removed the Check-in for Meditate on 2027-01-04."
    assert response.json["report"]["day"] == "2027-01-04"
    assert _card(response.json["report"], "Meditate")["done"] is False


def test_an_entry_on_a_past_day_is_recorded_on_that_day_without_a_time(web, cli, clock):
    cli("add Read --unit pages --goal 20")
    clock.now = THURSDAY

    response = web.post("/api/entries", json={"habit": "Read", "amount": 20, "day": "2027-01-05"})

    assert response.json["message"] == "Recorded an Entry of 20 pages for Read on 2027-01-05."
    assert _card(web.get("/api/report?day=2027-01-05").json, "Read")["done"] is True
    listing = web.get("/api/entries?habit=Read&day=2027-01-05").json["entries"]
    assert [(entry["time"], entry["text"]) for entry in listing] == [(None, "20 pages")]
    assert _card(web.get("/api/report").json, "Read")["progress"] == "0/20 pages"


def test_an_entry_sent_with_todays_day_keeps_the_current_time(web, cli):
    cli("add Read --unit pages")

    web.post("/api/entries", json={"habit": "Read", "amount": 5, "day": "2027-01-04"})

    listing = web.get("/api/entries?habit=Read").json["entries"]
    assert [entry["time"] for entry in listing] == ["09:00"]


def test_a_day_before_the_habit_was_created_is_refused(web, cli, clock):
    clock.now = THURSDAY
    cli("add Meditate")
    cli("add Read --unit pages")

    checkin = web.post("/api/checkin", json={"habit": "Meditate", "day": "2027-01-06"})
    entry = web.post("/api/entries", json={"habit": "Read", "amount": 3, "day": "2027-01-06"})

    assert (checkin.status, checkin.json) == (400, {"error": "2027-01-06 is before Meditate was created."})
    assert (entry.status, entry.json) == (400, {"error": "2027-01-06 is before Read was created."})


def test_a_future_day_is_refused(web, cli):
    cli("add Meditate")
    cli("add Read --unit pages")

    checkin = web.post("/api/checkin", json={"habit": "Meditate", "day": "2027-01-05"})
    entry = web.post("/api/entries", json={"habit": "Read", "amount": 3, "day": "2027-01-05"})

    assert (checkin.status, checkin.json) == (400, {"error": "2027-01-05 is in the future."})
    assert (entry.status, entry.json) == (400, {"error": "2027-01-05 is in the future."})


def test_a_day_the_habit_was_archived_is_refused(web, cli, clock):
    cli("add Meditate")
    clock.now = datetime(2027, 1, 5, 9, 0)
    cli("archive Meditate")
    clock.now = THURSDAY
    cli("restore Meditate")

    response = web.post("/api/checkin", json={"habit": "Meditate", "day": "2027-01-05"})

    assert response.status == 400
    assert response.json["error"].startswith("Meditate is Archived, so it takes no records.")
    assert web.post("/api/checkin", json={"habit": "Meditate", "day": "2027-01-04"}).status == 200


def test_a_bad_day_in_a_check_in_is_refused(web, cli):
    cli("add Meditate")

    response = web.post("/api/checkin", json={"habit": "Meditate", "day": "last week"})

    assert (response.status, response.json) == (400, {"error": "'last week' is not a date; use YYYY-MM-DD."})


def test_the_week_summary_counts_done_out_of_due_for_each_day(web, cli, clock):
    cli("add Meditate")
    cli("add Swim --days tue,wed")
    cli("checkin Meditate")
    clock.now = THURSDAY
    cli("checkin Meditate --day 2027-01-05")
    cli("checkin Swim --day 2027-01-05")

    week = web.get("/api/week?day=2027-01-06").json

    assert (week["start"], week["end"], week["today"]) == ("2027-01-04", "2027-01-10", "2027-01-07")
    assert week["label"] == "4 – 10 Jan"
    assert [(d["day"], d["letter"], d["number"], d["done"], d["due"], d["future"]) for d in week["days"]] == [
        ("2027-01-04", "M", 4, 1, 1, False),
        ("2027-01-05", "T", 5, 2, 2, False),
        ("2027-01-06", "W", 6, 0, 2, False),
        ("2027-01-07", "T", 7, 0, 1, False),
        ("2027-01-08", "F", 8, None, None, True),
        ("2027-01-09", "S", 9, None, None, True),
        ("2027-01-10", "S", 10, None, None, True),
    ]


def test_the_week_summary_is_this_week_unless_a_day_is_given(web, cli, clock):
    clock.now = THURSDAY

    week = web.get("/api/week").json

    assert week["start"] == "2027-01-04"
    assert week["days"][0]["due"] == 0


def test_the_week_summary_says_whether_there_is_a_later_week(web, clock):
    clock.now = THURSDAY

    assert web.get("/api/week?day=2027-01-01").json["has_next"] is True
    assert web.get("/api/week?day=2027-01-07").json["has_next"] is False


def test_the_week_summary_refuses_a_future_week(web):
    response = web.get("/api/week?day=2027-01-11")

    assert (response.status, response.json) == (400, {"error": "2027-01-11 is in the future."})
