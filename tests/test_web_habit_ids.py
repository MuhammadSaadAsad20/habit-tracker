"""Habits addressed by id in API URLs: /api/habits/<id>, plus archive, restore and delete.

A "/" (or any other awkward character) in a name no longer gets in the way.
"""

from web_helpers import cli, clock, db_path, web  # noqa: F401  (pytest fixtures)


def _listed(web, name):
    habits = web.get("/api/habits").json
    return next(h for h in habits["active"] + habits["archived"] if h["name"] == name)


def test_the_habits_list_and_the_report_carry_each_habits_id(web, cli):
    cli("add Read")
    web.post("/api/habits", json={"name": "Push/pull day"})

    listed = web.get("/api/habits").json["active"]
    report = web.get("/api/report").json["due"]

    assert {row["name"]: row["id"] for row in listed} == {"Read": 1, "Push/pull day": 2}
    assert {card["name"]: card["id"] for card in report} == {"Read": 1, "Push/pull day": 2}


def test_a_habit_with_a_slash_in_its_name_can_be_edited_archived_restored_and_deleted_by_id(web):
    web.post("/api/habits", json={"name": "Push/pull day"})
    habit_id = _listed(web, "Push/pull day")["id"]

    edited = web.patch(f"/api/habits/{habit_id}", json={"unit": "sets"})
    assert edited.status == 200
    assert (edited.json["habit"]["id"], edited.json["habit"]["unit"]) == (habit_id, "sets")

    assert web.post(f"/api/habits/{habit_id}/archive").json["message"] == "Archived Push/pull day."
    assert _listed(web, "Push/pull day") in web.get("/api/habits").json["archived"]

    assert web.post(f"/api/habits/{habit_id}/restore").json["message"] == "Restored Push/pull day."

    deleted = web.delete(f"/api/habits/{habit_id}", json={"confirmation": "push/pull day"})
    assert deleted.json["message"] == "Deleted Push/pull day and all its history."
    assert web.get("/api/habits").json == {"active": [], "archived": []}


def test_renaming_by_id_answers_with_the_renamed_row(web):
    web.post("/api/habits", json={"name": "Read"})

    response = web.patch("/api/habits/1", json={"name": "Read books"})

    assert response.json["habit"]["name"] == "Read books"
    assert response.json["habit"]["id"] == 1


def test_unknown_ids_give_404(web):
    web.post("/api/habits", json={"name": "Read"})

    for response in (
        web.patch("/api/habits/99", json={"unit": "pages"}),
        web.post("/api/habits/99/archive"),
        web.post("/api/habits/99/restore"),
        web.delete("/api/habits/99", json={"confirmation": "Read"}),
        web.patch("/api/habits/Read", json={"unit": "pages"}),  # Names no longer address Habits.
        web.post("/api/habits/0/archive"),
    ):
        assert response.status == 404, response.json
        assert response.json == {"error": "No such Habit."}
    assert _listed(web, "Read")["unit"] is None


def test_check_ins_and_entries_name_their_habit_by_id(web):
    web.post("/api/habits", json={"name": "Push/pull day"})
    web.post("/api/habits", json={"name": "Read", "unit": "pages"})

    checked = web.post("/api/checkin", json={"habit_id": 1})
    recorded = web.post("/api/entries", json={"habit_id": 2, "amount": 12})
    listing = web.get("/api/entries?habit_id=2").json

    assert checked.json["message"] == "Push/pull day done · today"
    assert recorded.json["message"] == "Recorded 12 pages for Read · today"
    assert (listing["habit"], listing["habit_id"], len(listing["entries"])) == ("Read", 2, 1)
    assert web.post("/api/uncheck", json={"habit_id": 1}).json["message"] == "Push/pull day unchecked · today"


def test_names_no_longer_say_which_habit_a_record_is_for(web):
    web.post("/api/habits", json={"name": "Read", "unit": "pages"})

    for response in (
        web.post("/api/checkin", json={"habit": "Read"}),
        web.post("/api/uncheck", json={"habit": "Read"}),
        web.post("/api/entries", json={"habit": "Read", "amount": 5}),
        web.get("/api/entries?habit=Read"),
    ):
        assert response.status == 400, response.json
        assert response.json == {"error": "Say which Habit: send its habit_id."}
    assert web.get("/api/report").json["due"][0]["total"] == 0


def test_records_for_an_unknown_habit_id_give_404(web):
    for response in (
        web.post("/api/checkin", json={"habit_id": 7}),
        web.post("/api/uncheck", json={"habit_id": "7"}),
        web.post("/api/entries", json={"habit_id": 7, "amount": 5}),
        web.get("/api/entries?habit_id=7"),
        web.post("/api/checkin", json={"habit_id": True}),
        web.post("/api/checkin", json={"habit_id": "Read"}),
    ):
        assert response.status == 404, response.json
        assert response.json == {"error": "No such Habit."}


def test_an_entrys_undo_puts_it_back_by_habit_id(web):
    web.post("/api/habits", json={"name": "Read", "unit": "pages"})
    entry_id = web.post("/api/entries", json={"habit_id": 1, "amount": 12}).json["entry_id"]
    web.patch("/api/habits/1", json={"name": "Read books"})  # A rename doesn't lose the Undo.

    removed = web.delete(f"/api/entries/{entry_id}").json

    assert removed["restore"]["habit_id"] == 1
    assert "habit" not in removed["restore"]
    assert web.post("/api/entries", json=removed["restore"]).status == 200
    assert web.get("/api/report").json["due"][0]["total"] == 12


def test_a_refused_record_for_an_archived_habit_carries_its_id_for_restore(web):
    web.post("/api/habits", json={"name": "Read", "unit": "pages"})
    web.post("/api/habits/1/archive")

    for response in (web.post("/api/checkin", json={"habit_id": 1}),
                     web.post("/api/entries", json={"habit_id": 1, "amount": 5})):
        assert response.status == 400
        assert response.json["archived_habit_id"] == 1
        assert "archived_habit" not in response.json
