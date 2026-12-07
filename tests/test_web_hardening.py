"""The web server refuses what it shouldn't answer: path tricks, cross-site writes, foreign hosts, bad bodies."""

import pytest

from web_helpers import clock, db_path, web  # noqa: F401  (pytest fixtures)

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
