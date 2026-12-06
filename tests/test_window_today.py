"""The window app's view of today: what it shows, read through the view model."""

from datetime import datetime

import pytest

from cli_helpers import run
from habit_tracker.view_model import Row, TodayView

MONDAY = datetime(2027, 1, 4, 9, 0)


class Clock:
    """A clock the test can move."""

    def __init__(self, now: datetime):
        self.now = now

    def __call__(self) -> datetime:
        return self.now


@pytest.fixture
def clock():
    return Clock(MONDAY)


@pytest.fixture
def cli(tmp_path, capsys, clock):
    """Run a `habit` command against the view's database, at the clock's time."""

    def run_command(command):
        code, out, err = run(tmp_path, capsys, command, now=clock.now)
        assert code == 0, err
        return out

    return run_command


@pytest.fixture
def view(tmp_path, clock):
    return TodayView(tmp_path / "habits.db", clock)


def test_heading_names_today(view):
    assert view.heading == "Today: Monday 4 Jan 2027"


def test_with_no_habits_the_view_is_empty(view):
    assert view.is_empty
    assert view.due == []
    assert view.not_due == []


def test_due_rows_show_done_progress_and_streak_as_the_cli_words_them(view, cli):
    cli("add Meditate")
    cli("add Read --unit pages --goal 20")
    cli("checkin Meditate")
    cli("log Read 15")

    view.refresh()

    assert view.due == [
        Row("Meditate", done=True, measured=False, progress="", streak="streak 1 day"),
        Row("Read", done=False, measured=True, progress="15/20 pages", streak="streak 0 days"),
    ]
    assert not view.is_empty


def test_a_habit_not_due_today_is_under_not_due(view, cli):
    cli("add Swim --days tue,thu")

    view.refresh()

    assert view.due == []
    assert [row.name for row in view.not_due] == ["Swim"]
    assert not view.is_empty


def test_a_weekly_target_met_this_week_is_under_not_due(view, cli, clock):
    cli("add Gym --weekly 1")
    cli("checkin Gym")
    clock.now = MONDAY.replace(day=5)

    view.refresh()

    assert view.due == []
    assert [(row.name, row.progress) for row in view.not_due] == [("Gym", "1/1 this week")]


def test_archived_habits_are_left_out(view, cli):
    cli("add Meditate")
    cli("add Floss")
    cli("archive Floss")

    view.refresh()

    assert [row.name for row in view.due] == ["Meditate"]
    assert view.not_due == []


def test_a_check_in_made_with_the_cli_appears_after_refresh(view, cli):
    cli("add Meditate")
    view.refresh()
    assert view.due[0].done is False

    cli("checkin Meditate")
    view.refresh()

    assert view.due[0].done is True
    assert view.due[0].streak == "streak 1 day"


def test_moving_past_midnight_shows_the_new_day_on_refresh(view, cli, clock):
    cli("add Meditate")
    cli("checkin Meditate")
    view.refresh()

    clock.now = datetime(2027, 1, 5, 0, 1)
    view.refresh()

    assert view.heading == "Today: Tuesday 5 Jan 2027"
    assert view.due == [
        Row("Meditate", done=False, measured=False, progress="", streak="streak 1 day"),
    ]


def test_the_status_line_starts_blank_and_shows_the_latest_message(view):
    assert (view.status, view.status_is_error) == ("", False)

    view.set_status("Something went wrong.", error=True)
    view.set_status("Checked in Meditate on 2027-01-04.")

    assert (view.status, view.status_is_error) == ("Checked in Meditate on 2027-01-04.", False)


def test_refresh_says_whether_anything_changed(view, cli, clock):
    cli("add Meditate")
    assert view.refresh() is True
    assert view.refresh() is False

    cli("checkin Meditate")
    assert view.refresh() is True

    clock.now = datetime(2027, 1, 5, 0, 1)
    assert view.refresh() is True
