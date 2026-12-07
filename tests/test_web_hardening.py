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
