"""Checking in and unchecking unmeasured Habits in the window, through the view model."""

from datetime import datetime

import pytest

from cli_helpers import run
from habit_tracker.view_model import TodayView

MONDAY = datetime(2027, 1, 4, 9, 0)


@pytest.fixture
def cli(tmp_path, capsys):
    """Run a `habit` command against the view's database on Monday."""

    def run_command(command):
        code, out, err = run(tmp_path, capsys, command, now=MONDAY)
        assert code == 0, err
        return out

    return run_command


@pytest.fixture
def view(tmp_path):
    return TodayView(tmp_path / "habits.db", lambda: MONDAY)


def test_checking_in_marks_the_row_done_and_extends_its_streak(view, cli):
    cli("add Meditate")
    view.refresh()

    view.check_in("Meditate")

    assert view.due[0].done is True
    assert view.due[0].streak == "streak 1 day"
    assert (view.status, view.status_is_error) == ("Checked in Meditate on 2027-01-04.", False)


def test_unchecking_reverses_a_check_in(view, cli):
    cli("add Meditate")
    view.check_in("Meditate")

    view.uncheck("Meditate")

    assert view.due[0].done is False
    assert view.due[0].streak == "streak 0 days"
    assert (view.status, view.status_is_error) == (
        "Removed the Check-in for Meditate on 2027-01-04.",
        False,
    )


def test_an_error_from_the_domain_shows_in_the_status_line_instead_of_raising(view, cli):
    cli("add Meditate")
    view.refresh()
    cli("archive Meditate")

    view.check_in("Meditate")

    assert (view.status, view.status_is_error) == (
        "Meditate is Archived, so it takes no records. Restore it first with: habit restore Meditate",
        True,
    )
    assert view.is_empty


def test_rows_say_whether_the_habit_is_measured(view, cli):
    cli("add Meditate")
    cli("add Read --unit pages --goal 20")

    view.refresh()

    assert [(row.name, row.measured) for row in view.due] == [
        ("Meditate", False),
        ("Read", True),
    ]
