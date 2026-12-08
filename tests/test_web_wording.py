"""App wording: friendly dates and amounts, never a database id or an ISO date.

The CLI keeps its own wording; only the web app's messages change.
"""

import re
from datetime import datetime

from web_helpers import cli, clock, db_path, habit_id, web  # noqa: F401  (pytest fixtures)

TUESDAY = datetime(2027, 1, 5, 9, 0)
THURSDAY = datetime(2027, 1, 7, 9, 0)


def test_checking_in_today_says_done_today(web, cli):
    cli("add Gym")

    assert web.post("/api/checkin", json={"habit_id": habit_id(web, "Gym")}).json["message"] == "Gym done · today"
    assert web.post("/api/checkin", json={"habit_id": habit_id(web, "Gym")}).json["message"] == "Gym was already done · today"
    assert web.post("/api/uncheck", json={"habit_id": habit_id(web, "Gym")}).json["message"] == "Gym unchecked · today"
    assert web.post("/api/uncheck", json={"habit_id": habit_id(web, "Gym")}).json["message"] == "Gym had no Check-in · today"


def test_past_days_are_worded_as_yesterday_or_a_short_date(web, cli, clock):
    cli("add Gym")
    clock.now = THURSDAY

    yesterday = web.post("/api/checkin", json={"habit_id": habit_id(web, "Gym"), "day": "2027-01-06"}).json["message"]
    earlier = web.post("/api/checkin", json={"habit_id": habit_id(web, "Gym"), "day": "2027-01-04"}).json["message"]

    assert yesterday == "Gym done · yesterday"
    assert earlier == "Gym done · Mon 4 Jan"


def test_a_day_in_another_year_names_the_year(web, cli, clock):
    clock.now = datetime(2026, 12, 30, 9, 0)
    cli("add Gym")
    clock.now = THURSDAY

    message = web.post("/api/checkin", json={"habit_id": habit_id(web, "Gym"), "day": "2026-12-31"}).json["message"]

    assert message == "Gym done · Thu 31 Dec 2026"


def test_entries_are_worded_with_friendly_amounts(web, cli):
    cli("add Read --unit pages")
    cli("add Walk --unit steps")

    read = web.post("/api/entries", json={"habit_id": habit_id(web, "Read"), "amount": 12.5}).json
    walk = web.post("/api/entries", json={"habit_id": habit_id(web, "Walk"), "amount": 1500000}).json

    assert read["message"] == "Recorded 12.5 pages for Read · today"
    assert walk["message"] == "Recorded 1,500,000 steps for Walk · today"


def test_removing_an_entry_says_how_much_went_not_its_id(web, cli):
    cli("add Read --unit pages")
    entry_id = web.post("/api/entries", json={"habit_id": habit_id(web, "Read"), "amount": 15}).json["entry_id"]

    removed = web.delete(f"/api/entries/{entry_id}")
    again = web.delete(f"/api/entries/{entry_id}")

    assert (removed.status, removed.json["message"]) == (200, "Removed 15 pages from Read")
    assert (again.status, again.json) == (400, {"error": "That Entry was already removed."})


def test_an_edit_says_updated_without_a_date(web, cli, clock):
    cli("add Stretch")
    clock.now = TUESDAY

    response = web.patch("/api/habits/1", json={"unit": "minutes"})

    assert response.json["message"] == "Updated Stretch"


def test_errors_name_days_with_friendly_dates(web, cli):
    cli("add Gym")

    future = web.post("/api/checkin", json={"habit_id": habit_id(web, "Gym"), "day": "2027-01-05"})
    before = web.post("/api/checkin", json={"habit_id": habit_id(web, "Gym"), "day": "2027-01-01"})

    assert future.json == {"error": "Tue 5 Jan is in the future."}
    assert before.json == {"error": "Fri 1 Jan is before Gym was created."}


def test_no_message_carries_a_database_id_or_an_iso_date(web, cli, clock):
    cli("add Gym")
    cli("add Read --unit pages")
    clock.now = TUESDAY
    entry = web.post("/api/entries", json={"habit_id": habit_id(web, "Read"), "amount": 3, "day": "2027-01-04"}).json
    messages = [
        entry["message"],
        web.delete(f"/api/entries/{entry['entry_id']}").json["message"],
        web.post("/api/checkin", json={"habit_id": habit_id(web, "Gym"), "day": "2027-01-04"}).json["message"],
        web.post("/api/checkin", json={"habit_id": habit_id(web, "Gym"), "day": "2027-01-04"}).json["message"],
        web.post("/api/uncheck", json={"habit_id": habit_id(web, "Gym"), "day": "2027-01-04"}).json["message"],
        web.post("/api/uncheck", json={"habit_id": habit_id(web, "Gym"), "day": "2027-01-04"}).json["message"],
        web.patch("/api/habits/1", json={"schedule": "WEEKLY_TARGET", "weekly_target": 3}).json["message"],
        web.post("/api/habits/1/archive").json["message"],
        web.post("/api/habits/1/restore").json["message"],
        web.post("/api/habits", json={"name": "Swim"}).json["message"],
        web.delete("/api/habits/3", json={"confirmation": "Swim"}).json["message"],
    ]

    for message in messages:
        assert not re.search(r"#\d", message), message
        assert not re.search(r"\d{4}-\d{2}-\d{2}", message), message
        assert "habit " not in message, message


def test_the_cli_keeps_its_own_wording(web, cli):
    cli("add Gym")
    web.post("/api/checkin", json={"habit_id": habit_id(web, "Gym")})

    assert cli("checkin Gym --day 2027-01-04") == "Gym was already checked in on 2027-01-04.\n"
