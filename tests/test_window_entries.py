"""Recording Entries for measured Habits from the window, through the view model."""

from datetime import datetime

import pytest

from cli_helpers import run
from habit_tracker.view_model import TodayView

MONDAY = datetime(2027, 1, 4, 9, 30)


@pytest.fixture
def cli(tmp_path, capsys):
    """Run a `habit` command against the view's database, on the same Monday."""

    def run_command(command):
        code, out, err = run(tmp_path, capsys, command, now=MONDAY)
        assert code == 0, err
        return out

    return run_command


@pytest.fixture
def view(tmp_path):
    return TodayView(tmp_path / "habits.db", lambda: MONDAY)


def due_row(view, name):
    return next(row for row in view.due if row.name == name)


def test_entries_up_to_the_daily_goal_shows_the_total_and_done(view, cli):
    cli("add Read --unit pages --goal 20")
    view.refresh()

    view.record_entry("Read", "12")
    assert due_row(view, "Read").progress == "12/20 pages"
    assert not due_row(view, "Read").done

    view.record_entry("Read", "10")
    assert due_row(view, "Read").progress == "22/20 pages"
    assert due_row(view, "Read").done


def test_the_status_names_the_entry_and_the_unlog_command_that_removes_it(view, cli):
    cli("add Read --unit pages --goal 20")
    cli("log Read 5")
    view.refresh()

    view.record_entry("Read", "12")

    assert not view.status_is_error
    assert view.status.startswith("Recorded an Entry of 12 pages for Read on 2027-01-04.")
    hint = "Undo in the terminal: habit unlog "
    assert hint in view.status
    command = view.status[view.status.index("habit unlog "):]
    cli(command.removeprefix("habit "))
    view.refresh()
    assert due_row(view, "Read").progress == "5/20 pages"


@pytest.mark.parametrize("amount", ["abc", "0", "-3", ""])
def test_an_amount_that_is_not_a_number_above_zero_is_refused_and_records_nothing(view, cli, amount):
    cli("add Read --unit pages --goal 20")
    view.refresh()

    view.record_entry("Read", amount)

    assert view.status_is_error
    assert view.status == "An Entry's quantity must be a number greater than zero."
    assert due_row(view, "Read").progress == "0/20 pages"
    assert "No Entries for Read" in cli("entries Read")


def test_a_measured_habit_with_no_goal_is_done_after_one_entry(view, cli):
    cli("add Run --unit km")
    view.refresh()
    assert not due_row(view, "Run").done

    view.record_entry("Run", "2.5")

    assert due_row(view, "Run").done
    assert due_row(view, "Run").progress == "2.5 km"


def test_a_refused_amount_stays_typed_in_its_row(view, cli):
    cli("add Read --unit pages --goal 20")
    cli("add Run --unit km")
    view.refresh()

    view.record_entry("Read", "abc")

    assert [(row.name, row.typed_amount) for row in view.due] == [("Read", "abc"), ("Run", "")]


def test_an_accepted_amount_leaves_the_box_empty(view, cli):
    cli("add Read --unit pages --goal 20")
    view.refresh()
    view.record_entry("Read", "abc")

    view.record_entry("Read", "12")

    assert due_row(view, "Read").typed_amount == ""
