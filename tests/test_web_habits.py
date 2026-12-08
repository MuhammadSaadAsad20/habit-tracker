"""The web app's Habits tab: listing Habits and adding them through GET/POST /api/habits."""

import sqlite3
from contextlib import closing

import pytest

from habit_tracker.domain import Tracker
from habit_tracker.storage import SCHEMA, Storage

from web_helpers import cli, clock, db_path, web  # noqa: F401  (pytest fixtures)


def _listed(web):
    """Each listed Habit as (name, description), active ones then Archived ones."""
    habits = web.get("/api/habits").json
    return ([(h["name"], h["description"]) for h in habits["active"]],
            [(h["name"], h["description"]) for h in habits["archived"]])


def test_an_every_day_habit_is_added_and_described_as_habit_list_does(web, cli):
    response = web.post("/api/habits", json={"name": "Meditate", "schedule": "EVERY_DAY"})

    assert response.status == 201
    assert response.json["message"] == "Added Meditate."
    assert _listed(web) == ([("Meditate", "daily")], [])
    assert "Meditate  daily" in cli("list")


def test_a_weekdays_habit_is_described_by_its_days(web, cli):
    web.post("/api/habits", json={"name": "Swim", "schedule": "ON_THESE_WEEKDAYS", "weekdays": [4, 0, 2]})

    assert _listed(web) == ([("Swim", "Mon, Wed, Fri")], [])
    assert "Swim  Mon, Wed, Fri" in cli("list")


def test_a_weekly_target_habit_is_described_by_its_target(web, cli):
    web.post("/api/habits", json={"name": "Gym", "schedule": "WEEKLY_TARGET", "weekly_target": 3})

    assert _listed(web) == ([("Gym", "Weekly target 3")], [])
    assert "Gym  Weekly target 3" in cli("list")


def test_a_measured_habit_shows_its_unit_and_daily_goal(web, cli):
    web.post("/api/habits", json={"name": "Read", "schedule": "EVERY_DAY", "unit": " pages ", "daily_goal": 20})
    web.post("/api/habits", json={"name": "Water", "schedule": "EVERY_DAY", "unit": "glasses", "daily_goal": ""})

    assert _listed(web) == ([("Read", "daily  in pages, Daily goal 20"), ("Water", "daily  in glasses")], [])
    assert "Read  daily  in pages, Daily goal 20" in cli("list")


def test_a_daily_goal_without_a_unit_is_dropped_as_the_sheet_disables_it(web):
    response = web.post("/api/habits", json={"name": "Walk", "schedule": "EVERY_DAY", "unit": " ", "daily_goal": 5})

    assert response.status == 201
    assert _listed(web) == ([("Walk", "daily")], [])


def test_settings_for_another_schedule_choice_are_ignored(web):
    web.post("/api/habits", json={"name": "Run", "schedule": "EVERY_DAY", "weekdays": [1], "weekly_target": 9})

    assert _listed(web) == ([("Run", "daily")], [])


@pytest.mark.parametrize("body, message", [
    ({"name": "  ", "schedule": "EVERY_DAY"}, "A Habit's name can't be blank."),
    ({"name": "Swim", "schedule": "ON_THESE_WEEKDAYS", "weekdays": []}, "Pick at least one day of the week."),
    ({"name": "Gym", "schedule": "WEEKLY_TARGET", "weekly_target": 0}, "A Weekly target must be between 1 and 7."),
    ({"name": "Gym", "schedule": "WEEKLY_TARGET", "weekly_target": 8}, "A Weekly target must be between 1 and 7."),
    ({"name": "Gym", "schedule": "WEEKLY_TARGET"}, "A Weekly target must be between 1 and 7."),
    ({"name": "Read", "schedule": "EVERY_DAY", "unit": "pages", "daily_goal": 0},
     "A Daily goal must be a number greater than zero."),
    ({"name": "Read", "schedule": "EVERY_DAY", "unit": "pages", "daily_goal": "lots"},
     "A Daily goal must be a number greater than zero."),
])
def test_invalid_input_is_refused_with_the_domains_message_and_adds_nothing(web, body, message):
    response = web.post("/api/habits", json=body)

    assert response.status == 400
    assert response.json["error"] == message
    assert _listed(web) == ([], [])


def test_a_duplicate_name_is_refused_ignoring_case(web):
    web.post("/api/habits", json={"name": "Read", "schedule": "EVERY_DAY"})

    response = web.post("/api/habits", json={"name": "read", "schedule": "EVERY_DAY"})

    assert (response.status, response.json["error"]) == (400, "A Habit named Read already exists.")
    assert _listed(web) == ([("Read", "daily")], [])


def test_archived_habits_are_listed_apart(web, cli):
    cli("add Read")
    cli("add Floss")
    cli("add Swim --days tue")
    cli("archive Floss")

    assert _listed(web) == ([("Read", "daily"), ("Swim", "Tue")], [("Floss", "daily")])


def _looks(rows):
    return {row["name"]: (row["colour"], row["emoji"]) for row in rows}


def test_a_chosen_colour_and_emoji_are_kept_and_shown_in_the_list_and_report(web):
    web.post("/api/habits", json={"name": "Stretch", "schedule": "EVERY_DAY", "colour": "#0891B2", "emoji": "🤸"})

    assert _looks(web.get("/api/habits").json["active"]) == {"Stretch": ("#0891B2", "🤸")}
    assert _looks(web.get("/api/report").json["due"]) == {"Stretch": ("#0891B2", "🤸")}


def test_unpicked_looks_default_by_id_as_cli_made_habits_do(web, cli):
    cli("add Floss")
    web.post("/api/habits", json={"name": "Origami", "schedule": "EVERY_DAY", "colour": None, "emoji": ""})

    # Floss suits Aquamarine and sparkles (✨); nothing suits Origami, so it falls back by id 2: Amber and star.
    expected = {"Floss": ("#2DD4BF", "✨"), "Origami": ("#FFB547", "⭐")}
    assert _looks(web.get("/api/habits").json["active"]) == expected
    assert _looks(web.get("/api/report").json["due"]) == expected


def test_a_colour_can_be_picked_and_the_emoji_left_to_default(web):
    web.post("/api/habits", json={"name": "Origami", "schedule": "EVERY_DAY", "colour": "#7C4DFF"})

    assert _looks(web.get("/api/report").json["due"]) == {"Origami": ("#7C4DFF", "✨")}


def test_a_colour_that_isnt_one_is_refused_and_adds_nothing(web):
    response = web.post("/api/habits", json={"name": "Stretch", "schedule": "EVERY_DAY", "colour": "red; x"})

    assert (response.status, response.json["error"]) == (400, "Pick a colour from the colour picker.")
    assert _listed(web) == ([], [])


def test_an_unpicked_emoji_suits_the_name_when_one_does(web):
    web.post("/api/habits", json={"name": "Read a book", "schedule": "EVERY_DAY"})
    web.post("/api/habits", json={"name": "Morning run", "schedule": "EVERY_DAY", "emoji": "🦄"})

    assert _looks(web.get("/api/habits").json["active"]) == {
        "Read a book": ("#60A5FA", "📚"),
        "Morning run": ("#FFB547", "🦄"),
    }


def test_the_add_sheet_previews_its_description_as_the_list_will_word_it(web):
    def preview(body):
        return web.post("/api/habits/describe", json=body).json

    assert preview({"schedule": "EVERY_DAY"}) == {"description": "daily", "problem": None}
    assert preview({"schedule": "ON_THESE_WEEKDAYS", "weekdays": [4, 0], "unit": "pages", "daily_goal": "20"}) == {
        "description": "Mon, Fri  in pages, Daily goal 20", "problem": None}
    assert preview({"schedule": "WEEKLY_TARGET", "weekly_target": 3, "daily_goal": "5"}) == {
        "description": "Weekly target 3", "problem": None}
    assert preview({"schedule": "ON_THESE_WEEKDAYS", "weekdays": []}) == {
        "description": None, "problem": "Pick at least one day of the week."}
    assert web.get("/api/habits").json == {"active": [], "archived": []}


def test_the_pickers_offer_the_three_schedules(web):
    schedules = web.get("/api/looks").json["schedules"]

    assert [(s["value"], s["label"], s["shows_weekdays"], s["shows_weekly_target"]) for s in schedules] == [
        ("EVERY_DAY", "Every day", False, False),
        ("ON_THESE_WEEKDAYS", "On these weekdays", True, False),
        ("WEEKLY_TARGET", "N days a week", False, True),
    ]


def test_the_pickers_offer_gems_and_icons_with_the_look_that_suits_the_name(web):
    looks = web.get("/api/looks?name=Drink%20water").json

    assert [gem["colour"] for gem in looks["gems"]][:2] == ["#FF5A7A", "#FFB547"]
    assert len(looks["gems"]) == 8
    assert (looks["suggested_icon"], looks["suggested_gem"]) == ("droplet", "#2DD4BF")
    nothing_suits = web.get("/api/looks?name=Origami").json
    assert (nothing_suits["suggested_icon"], nothing_suits["suggested_gem"]) == (None, None)


def test_the_pickers_offer_nothing_left_from_the_emoji_picker(web):
    looks = web.get("/api/looks?name=Drink%20water").json

    assert set(looks) == {"schedules", "gems", "icons", "suggested_icon", "suggested_gem"}
    assert all("icon" not in schedule for schedule in looks["schedules"])


def test_habit_looks_go_when_the_habit_is_deleted(web, cli, db_path):
    web.post("/api/habits", json={"name": "Origami", "schedule": "EVERY_DAY", "colour": "#7C4DFF", "emoji": "🦢"})
    with closing(Storage(db_path)) as storage:
        Tracker(storage).delete("Origami", "Origami")

    cli("add Kites")  # SQLite gives it the deleted Habit's id again.

    assert _looks(web.get("/api/habits").json["active"]) == {"Kites": ("#FF5A7A", "✨")}


def test_an_existing_database_gains_habit_looks_and_the_cli_reads_it_unchanged(db_path, cli, web):
    with closing(sqlite3.connect(db_path)) as db:  # A database from before the web app.
        db.executescript(SCHEMA.split("CREATE TABLE IF NOT EXISTS habit_looks")[0])
    cli("add Floss")
    listed, reported = cli("list"), cli("report")

    web.post("/api/habits", json={"name": "Origami", "schedule": "EVERY_DAY", "colour": "#7C4DFF", "emoji": "🦢"})

    assert _looks(web.get("/api/report").json["due"])["Origami"] == ("#7C4DFF", "🦢")
    assert cli("list") == listed + "  Origami  daily\n"
    assert cli("report") == reported + "  [ ] Origami  streak 0 days\n"
