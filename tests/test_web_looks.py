"""A Habit's look: a gem colour plus a Lucide icon, picked from its name unless chosen.

Rows in GET /api/habits and cards in GET /api/report carry `colour` (the gem's hex),
`gem` (its name, or null for a colour that isn't a gem), `icon` and `emoji`.
"""

import sqlite3
from contextlib import closing

from web_helpers import cli, clock, db_path, web  # noqa: F401  (pytest fixtures)

RUBY, AMBER, EMERALD, SAPPHIRE = "#FF5A7A", "#FFB547", "#34D399", "#60A5FA"
AMETHYST, TOPAZ, AQUAMARINE, ROSE_QUARTZ = "#A78BFA", "#FACC15", "#2DD4BF", "#F9A8D4"


def _row(web, name):
    habits = web.get("/api/habits").json
    return next(h for h in habits["active"] + habits["archived"] if h["name"] == name)


def _card(web, name):
    report = web.get("/api/report").json
    return next(c for c in report["due"] + report["not_due"] if c["name"] == name)


def _look(thing):
    return thing["icon"], thing["gem"], thing["colour"]


def test_automatic_looks_suit_the_name_for_new_and_cli_made_habits(web, cli):
    web.post("/api/habits", json={"name": "Read"})
    web.post("/api/habits", json={"name": "Run"})
    cli("add 'Drink water'")
    cli("add 'Morning read'")
    cli("add 'Evening run'")

    assert _look(_row(web, "Read")) == ("book-open", "Sapphire", SAPPHIRE)
    assert _look(_row(web, "Run")) == ("footprints", "Amber", AMBER)
    assert _look(_row(web, "Drink water")) == ("droplet", "Aquamarine", AQUAMARINE)
    assert _row(web, "Morning read")["icon"] == "book-open"
    assert _row(web, "Evening run")["icon"] == "footprints"
    assert _look(_card(web, "Drink water")) == ("droplet", "Aquamarine", AQUAMARINE)


def test_a_name_with_no_keyword_falls_back_by_id(web, cli):
    cli("add Origami")
    cli("add Kites")

    first, second = _row(web, "Origami"), _row(web, "Kites")

    assert (first["gem"], second["gem"]) == ("Ruby", "Amber")
    assert first["icon"] != second["icon"]
    assert (first["chosen_icon"], first["chosen_colour"], first["chosen_emoji"]) == (None, None, None)


def test_the_automatic_look_follows_a_rename(web, cli):
    cli("add Stretch")
    web.patch("/api/habits/1", json={"name": "Push/pull day"})

    assert _row(web, "Push/pull day")["icon"] == "dumbbell"


def test_explicit_picks_are_kept_across_edits_and_can_go_back_to_automatic(web):
    web.post("/api/habits", json={"name": "Read", "icon": "trophy", "colour": AMETHYST})

    web.patch("/api/habits/1", json={"name": "Read books", "unit": "pages"})
    kept = _row(web, "Read books")
    assert _look(kept) == ("trophy", "Amethyst", AMETHYST)
    assert (kept["chosen_icon"], kept["chosen_colour"]) == ("trophy", AMETHYST)

    response = web.patch("/api/habits/1", json={"icon": None, "colour": None})
    assert response.json["message"] == "Updated Read books"
    assert _look(_row(web, "Read books")) == ("book-open", "Sapphire", SAPPHIRE)
    assert _row(web, "Read books")["chosen_icon"] is None


def test_picking_only_an_icon_is_an_update(web):
    web.post("/api/habits", json={"name": "Read"})

    response = web.patch("/api/habits/1", json={"icon": "star"})

    assert response.json["message"] == "Updated Read"
    assert response.json["habit"]["icon"] == "star"


def test_an_icon_that_isnt_offered_is_refused_and_adds_nothing(web):
    response = web.post("/api/habits", json={"name": "Read", "icon": "../../etc"})

    assert (response.status, response.json) == (400, {"error": "Pick an icon from the icon picker."})
    assert web.get("/api/habits").json["active"] == []


def test_the_pickers_offer_the_eight_gems_and_the_icons_and_suggest_for_a_name(web):
    looks = web.get("/api/looks?name=Drink%20water").json

    assert [(gem["name"], gem["colour"]) for gem in looks["gems"]] == [
        ("Ruby", RUBY), ("Amber", AMBER), ("Emerald", EMERALD), ("Sapphire", SAPPHIRE),
        ("Amethyst", AMETHYST), ("Topaz", TOPAZ), ("Aquamarine", AQUAMARINE), ("Rose quartz", ROSE_QUARTZ),
    ]
    icons = [icon["name"] for icon in looks["icons"]]
    assert {"book-open", "footprints", "droplet", "dumbbell"} <= set(icons)
    assert "trash" not in icons and "chevron-left" not in icons  # Interface icons aren't Habit icons.
    assert all(icon["label"] for icon in looks["icons"])
    assert (looks["suggested_icon"], looks["suggested_gem"]) == ("droplet", AQUAMARINE)
    assert web.get("/api/looks?name=Origami").json["suggested_icon"] is None


def test_an_existing_emoji_look_still_comes_through(web):
    web.post("/api/habits", json={"name": "Origami", "emoji": "🦢"})

    assert _row(web, "Origami")["emoji"] == "🦢"
    assert _card(web, "Origami")["emoji"] == "🦢"


def test_a_database_without_the_icon_column_upgrades_in_place(db_path, web, cli):
    cli("add Read")
    listed = cli("list")
    with closing(sqlite3.connect(db_path)) as db, db:  # habit_looks as it was before icons.
        db.execute("DROP TABLE habit_looks")
        db.execute("CREATE TABLE habit_looks (habit_id INTEGER PRIMARY KEY"
                   " REFERENCES habits(id) ON DELETE CASCADE, colour TEXT, emoji TEXT)")
        db.execute("INSERT INTO habit_looks VALUES (1, '#7C4DFF', '🦢')")

    read = _row(web, "Read")
    assert (read["colour"], read["emoji"], read["icon"], read["gem"]) == ("#7C4DFF", "🦢", "book-open", None)

    web.patch("/api/habits/1", json={"icon": "star"})
    assert (_row(web, "Read")["icon"], _row(web, "Read")["emoji"]) == ("star", "🦢")
    assert cli("list") == listed
