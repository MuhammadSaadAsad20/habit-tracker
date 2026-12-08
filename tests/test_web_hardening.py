"""The web server refuses what it shouldn't answer: path tricks, cross-site writes, foreign hosts, bad bodies."""

import pytest

from habit_tracker.web.__main__ import main
from web_helpers import WebClient, cli, clock, db_path, web  # noqa: F401  (pytest fixtures)

TRICKY_PATHS = [
    "/..%5capi.py",
    "/css/..%5c..%5capi.py",
    "/C:%5cWindows%5cwin.ini",
    "/%2e%2e/pyproject.toml",
    "/%2e%2e/src/habit_tracker/web/api.py",
    "//etc/passwd",
    "/index.html%00.png",
    "/css/%2e%2e/index.html",
]


@pytest.mark.parametrize("path", TRICKY_PATHS)
def test_path_tricks_get_404_and_never_leak_a_file(web, path):
    response = web.get(path)

    assert response.status == 404
    assert b"import" not in response.body
    assert b"[fonts]" not in response.body
    assert b"<html" not in response.body.lower()


NEW_HABIT = b'{"name": "Meditate", "schedule": "EVERY_DAY"}'


def _add_habit(web, **headers):
    return web.request("POST", "/api/habits", headers=headers, body=NEW_HABIT)


def _habit_was_added(web) -> bool:
    return "Meditate" in web.get("/api/habits").text


@pytest.mark.parametrize("headers", [
    {"CONTENT_TYPE": "text/plain"},
    {"CONTENT_TYPE": ""},
    {"CONTENT_TYPE": "application/x-www-form-urlencoded"},
    {"HTTP_ORIGIN": "http://evil.example"},
    {"HTTP_ORIGIN": "http://localhost:9999"},
    {"HTTP_ORIGIN": "null"},
    {"HTTP_SEC_FETCH_SITE": "cross-site"},
], ids=["text-plain", "no-type", "form", "foreign-origin", "other-port-origin", "null-origin", "cross-site"])
def test_a_cross_site_write_is_refused_and_changes_nothing(web, headers):
    response = _add_habit(web, **headers)

    assert response.status == 403
    assert "error" in response.json
    assert not _habit_was_added(web)


def test_a_same_origin_json_write_still_works(web):
    response = _add_habit(web, HTTP_ORIGIN="http://localhost", HTTP_SEC_FETCH_SITE="same-origin",
                          CONTENT_TYPE="application/json; charset=utf-8")

    assert response.status == 201
    assert _habit_was_added(web)


def test_a_write_without_origin_headers_still_works(web):
    assert _add_habit(web).status == 201
    assert _habit_was_added(web)


def test_a_write_addressed_to_a_foreign_host_is_refused_and_changes_nothing(web):
    response = _add_habit(web, HTTP_HOST="evil.example", HTTP_ORIGIN="http://evil.example")

    assert response.status == 403
    assert not _habit_was_added(web)


@pytest.mark.parametrize("host", ["evil.example", "localhost.evil.example", "localhost:9999", ""])
def test_a_read_addressed_to_a_foreign_host_is_refused(web, host):
    for path in ("/", "/api/report"):
        response = web.request("GET", path, headers={"HTTP_HOST": host})
        assert response.status == 403, path
        assert b"<html" not in response.body.lower()


@pytest.mark.parametrize("host", ["localhost:8801", "127.0.0.1:8801", "[::1]:8801"])
def test_its_own_names_at_its_own_port_are_answered(web, host):
    response = web.request("GET", "/", headers={"HTTP_HOST": host, "SERVER_PORT": "8801"})

    assert response.status == 200


def test_a_body_over_16_kb_gives_413_and_changes_nothing(web):
    body = b'{"name": "Meditate", "schedule": "EVERY_DAY", "pad": "' + b"x" * 20_000 + b'"}'

    response = web.request("POST", "/api/habits", body=body)

    assert response.status == 413
    assert "error" in response.json
    assert not _habit_was_added(web)


@pytest.mark.parametrize("length", ["abc", "-5", "1e3"])
def test_a_bad_content_length_gives_400(web, length):
    response = web.request("POST", "/api/habits", body=NEW_HABIT, headers={"CONTENT_LENGTH": length})

    assert response.status == 400
    assert "error" in response.json
    assert not _habit_was_added(web)


def test_a_json_body_on_a_read_is_ignored(web):
    for path in ("/", "/api/report"):
        response = web.request("GET", path, body=b"{not json", headers={"CONTENT_LENGTH": "abc"})
        assert response.status == 200, path


def test_head_is_get_without_a_body(web):
    page = web.get("/")

    response = web.request("HEAD", "/")

    assert response.status == 200
    assert response.body == b""
    assert response.headers["content-type"] == page.headers["content-type"]
    assert response.headers["content-length"] == str(len(page.body))
    assert web.request("HEAD", "/api/report").status == 200


@pytest.mark.parametrize("method, path, headers", [
    ("GET", "/", {}),
    ("GET", "/js/core.js", {}),
    ("GET", "/api/report", {}),
    ("GET", "/nope.html", {}),
    ("GET", "/api/nope", {}),
    ("HEAD", "/", {}),
    ("GET", "/", {"HTTP_HOST": "evil.example"}),
    ("POST", "/api/habits", {"CONTENT_TYPE": "text/plain"}),
], ids=["page", "script", "api", "404", "api-404", "head", "foreign-host", "refused-write"])
def test_every_response_has_the_security_headers(web, method, path, headers):
    response = web.request(method, path, headers=headers, body=NEW_HABIT if method == "POST" else b"")

    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert response.headers["content-security-policy"] == (
        "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; frame-ancestors 'none'"
    )


def test_the_printed_wifi_address_is_answered_too(monkeypatch, tmp_path):
    monkeypatch.setenv("HABIT_TRACKER_DB", str(tmp_path / "habits.db"))
    started = {}
    main(["--port", "8801"], serve=lambda app, host, port: started.update(app=app),
         wifi_address=lambda: "192.168.1.23")
    client = WebClient(started["app"])

    def status(host):
        return client.request("GET", "/", headers={"HTTP_HOST": host, "SERVER_PORT": "8801"}).status

    assert status("192.168.1.23:8801") == 200
    assert status("192.168.1.99:8801") == 403


@pytest.mark.parametrize("body", [b"[1]", b'"x"', b"5", b"null", b"true"],
                         ids=["list", "string", "number", "null", "bool"])
@pytest.mark.parametrize("method, path", [
    ("POST", "/api/entries"),
    ("POST", "/api/checkin"),
    ("POST", "/api/habits"),
    ("PATCH", "/api/habits/1"),
])
def test_a_json_body_that_isnt_an_object_gives_400(web, method, path, body):
    web.post("/api/habits", json={"name": "Read", "unit": "pages"})

    response = web.request(method, path, body=body)

    assert response.status == 400
    assert "error" in response.json


HUGE_ID = "99999999999999999999"  # Past SQLite's 64-bit integers.


@pytest.mark.parametrize("method, path", [
    ("GET", f"/api/habits/{HUGE_ID}/stats"),
    ("PATCH", f"/api/habits/{HUGE_ID}"),
    ("POST", f"/api/habits/{HUGE_ID}/archive"),
    ("DELETE", f"/api/habits/{HUGE_ID}"),
])
def test_a_habit_id_too_big_for_the_database_is_not_found(web, method, path):
    web.post("/api/habits", json={"name": "Read"})

    response = web.request(method, path, json={} if method != "GET" else None)

    assert response.status == 404
    assert response.json == {"error": "No such Habit."}


def test_an_entry_id_too_big_for_the_database_is_an_unknown_entry(web):
    response = web.delete(f"/api/entries/{HUGE_ID}")

    assert response.status == 400
    assert response.json["error"] == "That Entry was already removed."


@pytest.mark.parametrize("digit", ["%D9%A1", "%EF%BC%91", "%C2%B9"], ids=["arabic-indic", "fullwidth", "superscript"])
def test_only_ascii_digits_make_an_id(web, cli, digit):
    cli("add Read --unit pages")
    cli("log Read 5")

    assert web.get(f"/api/habits/{digit}/stats").status == 404
    assert web.post(f"/api/habits/{digit}/archive").status == 404
    assert web.delete(f"/api/entries/{digit}").status == 400
    assert web.get("/api/habits").json["active"][0]["name"] == "Read"
    assert web.get("/api/report").json["due"][0]["total"] == 5
