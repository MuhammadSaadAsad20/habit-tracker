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
