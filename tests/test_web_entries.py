"""The web app's Entries: record, list and remove them through /api/entries."""

from web_helpers import cli, clock, db_path, web  # noqa: F401  (pytest fixtures)


def _card(web, name):
    return next(row for row in web.get("/api/report").json["due"] if row["name"] == name)


def test_recording_entries_adds_up_towards_the_daily_goal(web, cli):
    cli("add Read --unit pages --goal 20")

    first = web.post("/api/entries", json={"habit": "Read", "amount": "12"})
    second = web.post("/api/entries", json={"habit": "Read", "amount": "10"})

    assert first.status == 200
    assert first.json["message"] == "Recorded 12 pages for Read · today"
    assert second.json["entry_id"] != first.json["entry_id"]
    card = _card(web, "Read")
    assert (card["progress"], card["done"]) == ("22/20 pages", True)


def test_recording_answers_with_that_days_report_saying_whether_everything_is_done(web, cli, clock):
    cli("add Read --unit pages --goal 20")
    cli("add Run --unit km")
    web.post("/api/entries", json={"habit": "Run", "amount": 3})

    short = web.post("/api/entries", json={"habit": "Read", "amount": 5}).json["report"]
    enough = web.post("/api/entries", json={"habit": "Read", "amount": 15}).json["report"]

    assert (short["day"], short["counter"], short["all_done"]) == ("2027-01-04", "1/2 done", False)
    assert (enough["counter"], enough["all_done"]) == ("2/2 done", True)
    clock.now = clock.now.replace(day=5)
    past = web.post("/api/entries", json={"habit": "Run", "amount": 1, "day": "2027-01-04"}).json["report"]
    assert (past["day"], past["is_today"], past["all_done"]) == ("2027-01-04", False, True)


def test_a_measured_habit_with_no_goal_is_done_after_one_entry(web, cli):
    cli("add Run --unit km")
    assert _card(web, "Run")["done"] is False

    web.post("/api/entries", json={"habit": "Run", "amount": 3.5})

    card = _card(web, "Run")
    assert (card["progress"], card["done"]) == ("3.5 km", True)


def test_amounts_that_are_not_numbers_above_zero_are_refused_and_record_nothing(web, cli):
    cli("add Read --unit pages --goal 20")

    for amount in ("abc", "0", "-3", "", None):
        response = web.post("/api/entries", json={"habit": "Read", "amount": amount})
        assert response.status == 400
        assert response.json == {"error": "An Entry's quantity must be a number greater than zero."}

    assert _card(web, "Read")["progress"] == "0/20 pages"


def test_listing_a_days_entries_gives_their_ids_times_and_amounts(web, cli, clock):
    cli("add Read --unit pages --goal 20")
    first = web.post("/api/entries", json={"habit": "Read", "amount": "12"}).json["entry_id"]
    clock.now = clock.now.replace(hour=18, minute=30)
    second = web.post("/api/entries", json={"habit": "Read", "amount": "2.5"}).json["entry_id"]

    listing = web.get("/api/entries?habit=Read&day=2027-01-04")

    assert listing.status == 200
    assert listing.json == {
        "habit": "Read",
        "day": "2027-01-04",
        "unit": "pages",
        "entries": [
            {"id": first, "time": "09:00", "amount": 12, "text": "12 pages"},
            {"id": second, "time": "18:30", "amount": 2.5, "text": "2.5 pages"},
        ],
    }


def test_listing_defaults_to_today_and_is_empty_without_entries(web, cli):
    cli("add Run --unit km")

    listing = web.get("/api/entries?habit=Run").json

    assert (listing["day"], listing["entries"]) == ("2027-01-04", [])


def test_an_entry_backfilled_by_the_cli_without_a_time_is_listed_without_one(web, cli, clock):
    cli("add Run --unit km")
    clock.now = clock.now.replace(day=5)
    cli("log Run 4 --day 2027-01-04")

    entries = web.get("/api/entries?habit=Run&day=2027-01-04").json["entries"]

    assert [(row["time"], row["text"]) for row in entries] == [(None, "4 km")]


def test_listing_for_an_unknown_habit_or_a_bad_day_is_refused(web, cli):
    cli("add Run --unit km")

    assert web.get("/api/entries?habit=Nope").json == {"error": "No Habit named Nope."}
    bad_day = web.get("/api/entries?habit=Run&day=Tuesday")
    assert (bad_day.status, bad_day.json) == (400, {"error": "'Tuesday' is not a date; use YYYY-MM-DD."})


def test_removing_an_entry_by_its_id_undoes_it(web, cli):
    cli("add Read --unit pages --goal 20")
    keep = web.post("/api/entries", json={"habit": "Read", "amount": "12"}).json["entry_id"]
    oops = web.post("/api/entries", json={"habit": "Read", "amount": "100"}).json["entry_id"]

    response = web.delete(f"/api/entries/{oops}")

    assert (response.status, response.json) == (200, {"message": "Removed 100 pages from Read"})
    assert _card(web, "Read")["progress"] == "12/20 pages"
    assert [row["id"] for row in web.get("/api/entries?habit=Read").json["entries"]] == [keep]


def test_removing_an_unknown_or_already_removed_entry_is_refused(web, cli):
    cli("add Read --unit pages")
    entry = web.post("/api/entries", json={"habit": "Read", "amount": "5"}).json["entry_id"]
    web.delete(f"/api/entries/{entry}")

    again = web.delete(f"/api/entries/{entry}")
    words = web.delete("/api/entries/abc")

    assert (again.status, again.json) == (400, {"error": "That Entry was already removed."})
    assert (words.status, words.json) == (400, {"error": "That Entry was already removed."})


def test_a_measured_card_carries_its_total_goal_and_unit_for_the_progress_bar(web, cli):
    cli("add Read --unit pages --goal 20")
    cli("add Run --unit km")
    cli("add Meditate")
    web.post("/api/entries", json={"habit": "Read", "amount": "12"})
    web.post("/api/entries", json={"habit": "Read", "amount": "3"})

    rows = web.get("/api/report").json["due"]

    assert [(row["total"], row["goal"], row["unit"]) for row in rows] == [
        (15, 20, "pages"),
        (0, None, "km"),
        (0, None, None),
    ]
    assert rows[0]["goal_fraction"] == 0.75


def test_recording_for_an_unknown_habit_gives_the_domains_message(web):
    response = web.post("/api/entries", json={"habit": "Nope", "amount": "3"})

    assert (response.status, response.json) == (400, {"error": "No Habit named Nope."})
