"""The web app's edit sheet: PATCH /api/habits/<id>, archive, restore and delete."""

from datetime import datetime

from web_helpers import cli, clock, db_path, habit_id, web  # noqa: F401  (pytest fixtures)

TUESDAY = datetime(2027, 1, 5, 9, 0)


def _habit(web, name):
    """A Habit as GET /api/habits lists it, active or Archived."""
    habits = web.get("/api/habits").json
    return next(h for h in habits["active"] + habits["archived"] if h["name"] == name)


def _at(web, name, more=""):
    """The API URL of the Habit named `name` (any case): Habits are addressed by id."""
    habits = web.get("/api/habits").json
    habit = next(h for h in habits["active"] + habits["archived"] if h["name"].casefold() == name.casefold())
    return f"/api/habits/{habit['id']}{more}"


def _report_names(web):
    report = web.get("/api/report").json
    return [card["name"] for card in report["due"] + report["not_due"]]


def test_renaming_a_habit_keeps_its_history(web, cli, clock):
    web.post("/api/habits", json={"name": "Read"})
    web.post("/api/checkin", json={"habit_id": habit_id(web, "Read")})
    clock.now = TUESDAY
    web.post("/api/checkin", json={"habit_id": habit_id(web, "Read")})

    response = web.patch(_at(web, "Read"), json={"name": "Read books"})

    assert response.status == 200
    assert response.json["message"] == "Updated Read books"
    assert response.json["habit"]["name"] == "Read books"
    card = web.get("/api/report").json["due"][0]
    assert (card["name"], card["done"], card["streak_count"]) == ("Read books", True, 2)


def test_changing_the_schedule_unit_and_goal_takes_effect_from_today(web, cli, clock):
    web.post("/api/habits", json={"name": "Read", "unit": "pages", "daily_goal": 10})
    web.post("/api/entries", json={"habit_id": habit_id(web, "Read"), "amount": 10})
    clock.now = TUESDAY

    response = web.patch(_at(web, "Read"), json={
        "schedule": "ON_THESE_WEEKDAYS", "weekdays": [1, 3], "unit": "minutes", "daily_goal": 30})

    assert response.json["message"] == "Updated Read"
    assert response.json["habit"]["description"] == "Tue, Thu  in minutes, Daily goal 30"
    web.post("/api/entries", json={"habit_id": habit_id(web, "Read"), "amount": 12})
    assert web.get("/api/report").json["due"][0]["progress"] == "12/30 minutes"
    assert "[x] Read  10/10 pages" in cli("report --day 2027-01-04")


def test_a_weekly_target_and_every_day_can_be_chosen(web):
    web.post("/api/habits", json={"name": "Gym", "schedule": "ON_THESE_WEEKDAYS", "weekdays": [0]})

    web.patch(_at(web, "Gym"), json={"schedule": "WEEKLY_TARGET", "weekly_target": 3})
    assert _habit(web, "Gym")["description"] == "Weekly target 3"
    web.patch(_at(web, "Gym"), json={"schedule": "EVERY_DAY"})
    assert _habit(web, "Gym")["description"] == "daily"


def test_removing_the_unit_drops_the_daily_goal(web):
    web.post("/api/habits", json={"name": "Read", "unit": "pages", "daily_goal": 20})

    web.patch(_at(web, "Read"), json={"unit": "", "daily_goal": 20})

    habit = _habit(web, "Read")
    assert (habit["description"], habit["unit"], habit["daily_goal"]) == ("daily", None, None)


def test_removing_the_daily_goal_keeps_the_unit(web):
    web.post("/api/habits", json={"name": "Read", "unit": "pages", "daily_goal": 20})

    web.patch(_at(web, "Read"), json={"daily_goal": ""})

    assert _habit(web, "Read")["description"] == "daily  in pages"


def test_nothing_to_change_is_reported_as_the_domain_words_it(web):
    web.post("/api/habits", json={"name": "Read", "unit": "pages", "colour": "#16A34A", "emoji": "📚"})

    response = web.patch(_at(web, "Read"), json={
        "name": "Read", "schedule": "EVERY_DAY", "unit": "pages", "daily_goal": "",
        "colour": "#16a34a", "emoji": "📚"})

    assert response.status == 200
    assert response.json["message"] == "Nothing to change for Read."


def test_changing_only_the_emoji_and_colour_restyles_its_card(web):
    web.post("/api/habits", json={"name": "Read", "colour": "#16A34A", "emoji": "📚"})

    response = web.patch(_at(web, "Read"), json={"colour": "#db2777", "emoji": "🎨"})

    assert response.json["message"] == "Updated Read"
    card = web.get("/api/report").json["due"][0]
    assert (card["colour"], card["emoji"]) == ("#DB2777", "🎨")


def test_the_colour_and_emoji_can_go_back_to_automatic(web):
    web.post("/api/habits", json={"name": "Origami", "colour": "#7C4DFF", "emoji": "🦄"})
    assert (_habit(web, "Origami")["chosen_colour"], _habit(web, "Origami")["chosen_emoji"]) == ("#7C4DFF", "🦄")

    response = web.patch(_at(web, "Origami"), json={"colour": None, "emoji": None})

    assert response.json["message"] == "Updated Origami"
    habit = _habit(web, "Origami")
    # Habit id 1's automatic gem (Ruby) and icon (sparkles, drawn as ✨): nothing in "Origami" suggests one.
    assert (habit["colour"], habit["emoji"]) == ("#FF5A7A", "✨")
    assert (habit["chosen_colour"], habit["chosen_emoji"]) == (None, None)


def test_an_automatic_emoji_suits_the_name_as_on_the_add_sheet(web):
    web.post("/api/habits", json={"name": "Read", "emoji": "🦄"})

    web.patch(_at(web, "Read"), json={"emoji": None})

    assert _habit(web, "Read")["emoji"] == "📚"


def test_looks_left_out_of_an_edit_stay_as_they_are(web):
    web.post("/api/habits", json={"name": "Origami", "colour": "#7C4DFF", "emoji": "🦄"})

    web.patch(_at(web, "Origami"), json={"unit": "folds"})
    nothing = web.patch(_at(web, "Origami"), json={"colour": "#7c4dff"})

    assert nothing.json["message"] == "Nothing to change for Origami."
    habit = _habit(web, "Origami")
    assert (habit["colour"], habit["emoji"], habit["unit"]) == ("#7C4DFF", "🦄", "folds")


def test_edit_errors_are_refused_with_the_domains_message(web):
    web.post("/api/habits", json={"name": "Read"})
    web.post("/api/habits", json={"name": "Swim"})

    def error(name, body):
        response = web.patch(_at(web, name), json=body)
        assert response.status == 400
        return response.json["error"]

    assert error("Read", {"name": "swim"}) == "A Habit named Swim already exists."
    assert error("Read", {"name": "  "}) == "A Habit's name can't be blank."
    assert error("Read", {"schedule": "WEEKLY_TARGET", "weekly_target": 9}) == "A Weekly target must be between 1 and 7."
    assert error("Read", {"schedule": "ON_THESE_WEEKDAYS", "weekdays": []}) == "Pick at least one day of the week."
    assert error("Read", {"unit": "pages", "daily_goal": -1}) == "A Daily goal must be a number greater than zero."
    assert error("Read", {"colour": "red"}) == "Pick a colour from the colour picker."
    assert _habit(web, "Read")["description"] == "daily"


def test_archiving_hides_the_habit_from_the_report_and_lists_it_as_archived(web):
    web.post("/api/habits", json={"name": "Read"})
    web.post("/api/habits", json={"name": "Floss"})

    response = web.post(_at(web, "floss", "/archive"))

    assert response.status == 200
    assert response.json["message"] == "Archived Floss."
    assert _report_names(web) == ["Read"]
    habits = web.get("/api/habits").json
    assert [h["name"] for h in habits["archived"]] == ["Floss"]
    assert [h["name"] for h in habits["active"]] == ["Read"]


def test_restoring_brings_it_back(web):
    web.post("/api/habits", json={"name": "Floss"})
    web.post(_at(web, "Floss", "/archive"))

    response = web.post(_at(web, "Floss", "/restore"))

    assert response.json["message"] == "Restored Floss."
    assert _report_names(web) == ["Floss"]
    assert web.get("/api/habits").json["archived"] == []


def test_records_for_an_archived_habit_are_refused_without_naming_a_command(web):
    web.post("/api/habits", json={"name": "Read", "unit": "pages"})
    web.post(_at(web, "Read", "/archive"))

    checkin = web.post("/api/checkin", json={"habit_id": habit_id(web, "Read")})
    entry = web.post("/api/entries", json={"habit_id": habit_id(web, "Read"), "amount": 5})

    for response in (checkin, entry):
        assert response.status == 400
        assert response.json["error"] == "Read is Archived, so it takes no records. Restore it first in the Habits tab."


def test_a_refused_record_for_an_archived_habit_names_it_so_the_app_can_offer_restore(web):
    web.post("/api/habits", json={"name": "Read", "unit": "pages"})
    web.post(_at(web, "Read", "/archive"))

    for response in (web.post("/api/checkin", json={"habit_id": habit_id(web, "Read")}),
                     web.post("/api/entries", json={"habit_id": habit_id(web, "Read"), "amount": 5})):
        assert response.json["archived_habit_id"] == habit_id(web, "Read")
    assert "archived_habit_id" not in web.post("/api/checkin", json={"habit_id": 7}).json
    assert "archived_habit_id" not in web.post("/api/checkin", json={"habit_id": 1, "day": "2027-01-05"}).json


def test_no_message_the_app_shows_names_a_habit_command(web):
    web.post("/api/habits", json={"name": "Floss"})

    messages = [
        web.post("/api/entries", json={"habit_id": habit_id(web, "Floss"), "amount": 5}).json["error"],
        web.post(_at(web, "Floss", "/archive")).json["message"],
        web.post("/api/checkin", json={"habit_id": habit_id(web, "Floss")}).json["error"],
    ]

    assert all("habit " not in message and "--" not in message for message in messages), messages


def test_delete_is_refused_unless_the_typed_name_matches(web):
    web.post("/api/habits", json={"name": "Read"})
    web.post("/api/checkin", json={"habit_id": habit_id(web, "Read")})

    wrong = web.delete(_at(web, "Read"), json={"confirmation": "Rea"})
    missing = web.delete(_at(web, "Read"))

    assert (wrong.status, wrong.json["error"]) == (400, "That didn't match Read. Nothing deleted.")
    assert (missing.status, missing.json["error"]) == (400, "That didn't match Read. Nothing deleted.")
    card = web.get("/api/report").json["due"][0]
    assert (card["name"], card["done"]) == ("Read", True)


def test_delete_with_the_name_typed_in_any_case_removes_the_habit_its_history_and_looks(web, cli):
    web.post("/api/habits", json={"name": "Read", "unit": "pages", "colour": "#DB2777", "emoji": "🎨"})
    web.post("/api/entries", json={"habit_id": habit_id(web, "Read"), "amount": 12})

    response = web.delete(_at(web, "Read"), json={"confirmation": " read "})

    assert response.status == 200
    assert response.json["message"] == "Deleted Read and all its history."
    assert web.get("/api/habits").json == {"active": [], "archived": []}
    # A new Habit of the same name starts afresh: no Entries and the default looks, not the old ones.
    web.post("/api/habits", json={"name": "Read", "unit": "pages"})
    card = web.get("/api/report").json["due"][0]
    assert (card["total"], card["colour"], card["emoji"]) == (0, "#60A5FA", "📚")
