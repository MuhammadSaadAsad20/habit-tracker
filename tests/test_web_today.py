"""The web app's Today tab: today's Daily Report through GET /api/report."""

import re
from datetime import datetime

from web_helpers import cli, clock, db_path, web  # noqa: F401  (pytest fixtures)


def test_the_report_heading_names_today(web):
    response = web.get("/api/report")

    assert response.status == 200
    assert response.json["heading"] == "Monday 4 Jan"
    assert response.json["day"] == "2027-01-04"


def _cards(rows):
    """The parts of each card that come from the Daily Report (not its looks)."""
    return [{key: row[key] for key in ("name", "done", "measured", "progress", "streak")} for row in rows]


def test_due_cards_show_done_progress_and_streak_as_the_cli_words_them(web, cli):
    cli("add Meditate")
    cli("add Read --unit pages --goal 20")
    cli("add Gym --weekly 3")
    cli("checkin Meditate")
    cli("log Read 15")

    report = web.get("/api/report").json

    assert _cards(report["due"]) == [
        {"name": "Meditate", "done": True, "measured": False, "progress": "", "streak": "streak 1 day"},
        {"name": "Read", "done": False, "measured": True, "progress": "15/20 pages", "streak": "streak 0 days"},
        {"name": "Gym", "done": False, "measured": False, "progress": "0/3 this week", "streak": "streak 0 weeks"},
    ]


def test_the_counter_says_how_many_due_habits_are_done(web, cli):
    cli("add Meditate")
    cli("add Floss")
    cli("add Read --unit pages --goal 20")
    cli("add Swim --days tue")
    cli("checkin Meditate")
    cli("log Read 25")

    report = web.get("/api/report").json

    assert (report["done_count"], report["due_count"], report["counter"]) == (2, 3, "2/3 done")


def test_with_no_habits_the_report_is_empty_with_a_friendly_message(web):
    report = web.get("/api/report").json

    assert report["empty"] is True
    assert (report["due"], report["not_due"]) == ([], [])
    assert report["empty_message"] == "No Habits yet."


def test_with_only_habits_not_due_the_report_is_not_empty(web, cli):
    cli("add Swim --days tue")

    assert web.get("/api/report").json["empty"] is False


def test_archived_habits_are_left_out(web, cli):
    cli("add Meditate")
    cli("add Floss")
    cli("archive Floss")

    report = web.get("/api/report").json

    assert [row["name"] for row in report["due"]] == ["Meditate"]
    assert report["not_due"] == []


def test_each_habit_gets_its_own_default_colour_and_emoji_that_stay_put(web, cli):
    # Names no keyword suits, so each falls back by id (names that suit one share its gem).
    names = ["Origami", "Kites", "Chess", "Knots", "Poetry", "Puzzles", "Juggling", "Lego"]
    for name in names:
        cli(f"add {name}")

    first = web.get("/api/report").json["due"]
    again = web.get("/api/report").json["due"]

    colours = [row["colour"] for row in first]
    assert len(set(colours)) == len(names)
    assert all(re.fullmatch(r"#[0-9A-F]{6}", colour) for colour in colours)
    assert len({row["emoji"] for row in first}) == len(names)
    assert [(row["colour"], row["emoji"]) for row in again] == [(row["colour"], row["emoji"]) for row in first]


def test_a_habits_looks_follow_it_not_its_place_in_the_report(web, cli):
    cli("add Meditate")
    cli("add Floss")
    before = {row["name"]: (row["colour"], row["emoji"]) for row in web.get("/api/report").json["due"]}

    cli("archive Meditate")
    after = web.get("/api/report").json["due"]

    assert [(row["name"], (row["colour"], row["emoji"])) for row in after] == [("Floss", before["Floss"])]


def test_a_measured_card_says_how_far_it_is_towards_its_daily_goal(web, cli):
    cli("add Read --unit pages --goal 20")
    cli("add Run --unit km")
    cli("add Meditate")
    cli("log Read 15")

    rows = web.get("/api/report").json["due"]

    assert [row["goal_fraction"] for row in rows] == [0.75, None, None]


def test_the_goal_fraction_stops_at_one(web, cli):
    cli("add Read --unit pages --goal 20")
    cli("log Read 30")

    assert web.get("/api/report").json["due"][0]["goal_fraction"] == 1


def test_a_check_in_made_with_the_cli_appears_in_the_next_report(web, cli):
    cli("add Meditate")
    assert web.get("/api/report").json["due"][0]["done"] is False

    cli("checkin Meditate")
    row = web.get("/api/report").json["due"][0]

    assert (row["done"], row["streak"]) == (True, "streak 1 day")


def test_moving_past_midnight_gives_the_new_days_report(web, cli, clock):
    cli("add Meditate")
    cli("checkin Meditate")
    web.get("/api/report")

    clock.now = datetime(2027, 1, 5, 0, 1)
    report = web.get("/api/report").json

    assert (report["day"], report["heading"], report["counter"]) == ("2027-01-05", "Tuesday 5 Jan", "0/1 done")
    assert (report["due"][0]["done"], report["due"][0]["streak"]) == (False, "streak 1 day")


def test_a_habit_not_due_today_is_under_not_due(web, cli):
    cli("add Swim --days tue,thu")

    report = web.get("/api/report").json

    assert report["due"] == []
    assert [row["name"] for row in report["not_due"]] == ["Swim"]


def test_a_weekly_target_met_this_week_is_under_not_due_and_done(web, cli, clock):
    cli("add Gym --weekly 1")
    cli("checkin Gym")
    clock.now = clock.now.replace(day=5)

    report = web.get("/api/report").json

    assert report["due"] == []
    assert [(row["name"], row["progress"], row["done"]) for row in report["not_due"]] == [
        ("Gym", "1/1 this week", False)
    ]
