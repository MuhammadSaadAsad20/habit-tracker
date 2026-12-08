"""Starting the web app: `habit-web` / `python -m habit_tracker.web`, its options and what it prints."""

from datetime import datetime

import pytest

from cli_helpers import run
from habit_tracker.web.__main__ import main
from web_helpers import WebClient


class FakeServer:
    """Stands in for the real server: remembers what it was asked to serve."""

    def __call__(self, app, host, port):
        self.app, self.host, self.port = app, host, port


@pytest.fixture
def serve():
    return FakeServer()


def start(argv, serve, address="192.168.1.23"):
    return main(argv, serve=serve, wifi_address=lambda: address)


def test_by_default_it_listens_on_all_interfaces_on_port_8765(serve):
    start([], serve)

    assert (serve.host, serve.port) == ("0.0.0.0", 8765)


def test_port_picks_the_port(serve):
    start(["--port", "9000"], serve)

    assert serve.port == 9000


def test_local_only_allows_this_pc(serve):
    start(["--local"], serve)

    assert serve.host == "127.0.0.1"


def test_it_prints_the_pc_and_phone_addresses_and_the_network_warning(serve, capsys):
    start(["--port", "9000"], serve)

    out = capsys.readouterr().out
    assert "http://localhost:9000" in out
    assert "http://192.168.1.23:9000" in out
    assert "Anyone on the same Wi-Fi can use it" in out


def test_with_local_it_prints_only_the_pc_address(serve, capsys):
    start(["--local"], serve)

    out = capsys.readouterr().out
    assert "http://localhost:8765" in out
    assert "192.168.1.23" not in out
    assert "Wi-Fi" not in out


def test_without_a_wifi_address_it_says_the_phone_cannot_be_offered_one(serve, capsys):
    start([], serve, address=None)

    out = capsys.readouterr().out
    assert "http://localhost:8765" in out
    assert "couldn't find this PC's Wi-Fi address" in out


def test_it_uses_the_database_the_cli_uses_honouring_habit_tracker_db(serve, tmp_path, capsys, monkeypatch):
    monkeypatch.setenv("HABIT_TRACKER_DB", str(tmp_path / "habits.db"))
    # The CLI helper uses tmp_path / "habits.db" too; the started app runs on the real clock.
    run(tmp_path, capsys, "add Meditate", now=datetime.now())

    start(["--local"], serve)
    report = WebClient(serve.app).get("/api/report").json

    assert [row["name"] for row in report["due"]] == ["Meditate"]
