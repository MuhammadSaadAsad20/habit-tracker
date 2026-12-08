"""The Add / Edit dialog's errors: a refused form says which field it is about, so the
dialog can show the domain's message under that field and focus it."""

from web_helpers import cli, clock, db_path, habit_id, web  # noqa: F401  (pytest fixtures)


def _id(web, name):
    habits = web.get("/api/habits").json
    return next(h["id"] for h in habits["active"] + habits["archived"] if h["name"] == name)


def test_a_blank_name_is_about_the_name_field(web):
    response = web.post("/api/habits", json={"name": "  "})

    assert response.status == 400
    assert response.json == {"error": "A Habit's name can't be blank.", "field": "name"}


def test_a_taken_name_is_about_the_name_field_on_add_and_on_rename(web):
    web.post("/api/habits", json={"name": "Read"})
    web.post("/api/habits", json={"name": "Push/pull day"})

    added = web.post("/api/habits", json={"name": "read"})
    renamed = web.patch(f"/api/habits/{_id(web, 'Push/pull day')}", json={"name": "READ"})

    assert added.json == {"error": "A Habit named Read already exists.", "field": "name"}
    assert renamed.json == {"error": "A Habit named Read already exists.", "field": "name"}


def test_no_ticked_weekday_is_about_the_weekdays(web):
    response = web.post("/api/habits", json={"name": "Gym", "schedule": "ON_THESE_WEEKDAYS", "weekdays": []})

    assert response.json == {"error": "Pick at least one day of the week.", "field": "weekdays"}


def test_a_weekly_target_out_of_range_is_about_the_weekly_target(web):
    response = web.post("/api/habits", json={"name": "Swim", "schedule": "WEEKLY_TARGET", "weekly_target": 9})

    assert response.json == {"error": "A Weekly target must be between 1 and 7.", "field": "weekly_target"}


def test_a_bad_daily_goal_is_about_the_daily_goal_on_add_and_on_edit(web):
    web.post("/api/habits", json={"name": "Read", "unit": "pages"})

    added = web.post("/api/habits", json={"name": "Water", "unit": "glasses", "daily_goal": "lots"})
    edited = web.patch(f"/api/habits/{_id(web, 'Read')}", json={"unit": "pages", "daily_goal": "-3"})

    expected = {"error": "A Daily goal must be a number greater than zero.", "field": "daily_goal"}
    assert added.json == expected
    assert edited.json == expected


def test_a_look_the_picker_does_not_offer_is_about_the_look(web):
    response = web.post("/api/habits", json={"name": "Read", "icon": "not-an-icon"})

    assert response.json == {"error": "Pick an icon from the icon picker.", "field": "look"}


def test_other_refusals_name_no_field(web):
    response = web.post("/api/checkin", json={"habit_id": 7})

    assert response.status in (400, 404)
    assert "field" not in response.json
