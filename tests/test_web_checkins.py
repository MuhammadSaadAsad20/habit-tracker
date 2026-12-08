"""Checking in and unchecking from the Today tab: POST /api/checkin and POST /api/uncheck."""

from web_helpers import cli, clock, db_path, habit_id, web  # noqa: F401  (pytest fixtures)


def _card(report, name):
    return next(row for row in report["due"] if row["name"] == name)


def test_checking_in_makes_the_card_done_and_extends_its_streak(web, cli):
    cli("add Meditate")

    response = web.post("/api/checkin", json={"habit_id": habit_id(web, "Meditate")})

    assert response.status == 200
    assert response.json["message"] == "Meditate done · today"
    card = _card(response.json["report"], "Meditate")
    assert (card["done"], card["streak"]) == (True, "streak 1 day")
    assert response.json["report"]["counter"] == "1/1 done"


def test_unchecking_reverses_a_check_in(web, cli):
    cli("add Meditate")
    web.post("/api/checkin", json={"habit_id": habit_id(web, "Meditate")})

    response = web.post("/api/uncheck", json={"habit_id": habit_id(web, "Meditate")})

    assert response.status == 200
    assert response.json["message"] == "Meditate unchecked · today"
    card = _card(response.json["report"], "Meditate")
    assert (card["done"], card["streak"]) == (False, "streak 0 days")
    assert web.get("/api/report").json["counter"] == "0/1 done"


def test_checking_in_twice_says_so_in_the_domains_words(web, cli):
    cli("add Meditate")
    web.post("/api/checkin", json={"habit_id": habit_id(web, "Meditate")})

    response = web.post("/api/checkin", json={"habit_id": habit_id(web, "Meditate")})

    assert response.json["message"] == "Meditate was already done · today"


def test_a_check_in_from_the_cli_can_be_unchecked_in_the_app(web, cli):
    cli("add Meditate")
    cli("checkin Meditate")

    response = web.post("/api/uncheck", json={"habit_id": habit_id(web, "Meditate")})

    assert response.json["message"] == "Meditate unchecked · today"
    assert response.json["report"]["counter"] == "0/1 done"


def test_an_unknown_habit_is_refused_with_a_404(web):
    response = web.post("/api/checkin", json={"habit_id": 7})

    assert (response.status, response.json) == (404, {"error": "No such Habit."})


def test_an_archived_habit_is_refused_and_nothing_changes(web, cli):
    cli("add Meditate")
    cli("archive Meditate")

    response = web.post("/api/checkin", json={"habit_id": habit_id(web, "Meditate")})

    assert response.status == 400
    assert "Archived" in response.json["error"]
    cli("restore Meditate")
    assert _card(web.get("/api/report").json, "Meditate")["done"] is False


def test_a_request_without_a_habit_is_refused(web):
    response = web.post("/api/uncheck", json={})

    assert response.status == 400
    assert "habit" in response.json["error"]


def test_the_report_says_when_every_due_habit_is_done(web, cli):
    cli("add Meditate")
    cli("add Floss")
    cli("add Swim --days tue")

    assert web.get("/api/report").json["all_done"] is False
    first = web.post("/api/checkin", json={"habit_id": habit_id(web, "Meditate")}).json["report"]
    last = web.post("/api/checkin", json={"habit_id": habit_id(web, "Floss")}).json["report"]

    assert (first["all_done"], last["all_done"]) == (False, True)


def test_a_day_with_nothing_due_is_not_all_done(web, cli):
    cli("add Swim --days tue")

    assert web.get("/api/report").json["all_done"] is False
