"""The window's folding add form, built hidden against a temporary database."""

from datetime import datetime

import pytest

from cli_helpers import run
from habit_tracker.app import HabitWindow
from habit_tracker.view_model import DAYS_A_WEEK, EVERY_DAY, ON_THESE_WEEKDAYS, TodayView

MONDAY = datetime(2027, 1, 4, 9, 0)


@pytest.fixture
def window(root, tmp_path, capsys):
    """Build the window after running some `habit` commands against its database."""

    def build(*commands):
        for command in commands:
            code, _, err = run(tmp_path, capsys, command, now=MONDAY)
            assert code == 0, err
        return HabitWindow(root, TodayView(tmp_path / "habits.db", lambda: MONDAY))

    return build


def test_the_form_starts_unfolded_when_there_are_no_habits(window):
    assert window().add_form.unfolded


def test_the_form_starts_folded_when_there_are_habits(window):
    assert not window("add Meditate").add_form.unfolded


def test_the_add_habit_button_folds_and_unfolds_the_form(window):
    form = window().add_form

    form.toggle()
    assert not form.unfolded
    form.toggle()
    assert form.unfolded


def test_each_schedule_choice_shows_its_own_fields(window):
    form = window().add_form
    assert (form.weekdays_shown, form.weekly_target_shown) == (False, False)

    form.schedule.set(ON_THESE_WEEKDAYS)
    assert (form.weekdays_shown, form.weekly_target_shown) == (True, False)

    form.schedule.set(DAYS_A_WEEK)
    assert (form.weekdays_shown, form.weekly_target_shown) == (False, True)

    form.schedule.set(EVERY_DAY)
    assert (form.weekdays_shown, form.weekly_target_shown) == (False, False)


def test_the_daily_goal_is_disabled_until_there_is_a_unit(window):
    form = window().add_form
    assert not form.goal_enabled

    form.unit.set("pages")
    assert form.goal_enabled

    form.unit.set("  ")
    assert not form.goal_enabled


def test_a_successful_add_shows_the_habit_then_clears_and_folds_the_form(window):
    app = window()
    form = app.add_form
    form.name.set("Read")
    form.schedule.set(DAYS_A_WEEK)
    form.weekly_target.set("3")
    form.unit.set("pages")
    form.daily_goal.set("20")

    form.submit()

    assert [row.name for row in app.view.due] == ["Read"]
    assert app.view.status == "Added Read."
    assert not form.unfolded
    assert (form.name.get(), form.schedule.get(), form.weekly_target.get()) == ("", EVERY_DAY, "")
    assert (form.unit.get(), form.daily_goal.get(), form.goal_enabled) == ("", "", False)


def test_a_refused_add_keeps_the_form_open_with_what_was_typed(window):
    app = window("add Read")
    form = app.add_form
    form.unfold()
    form.name.set("read")
    form.schedule.set(ON_THESE_WEEKDAYS)
    form.days[2].set(True)

    form.submit()

    assert (app.view.status, app.view.status_is_error) == ("A Habit named Read already exists.", True)
    assert form.unfolded
    assert (form.name.get(), form.days[2].get()) == ("read", True)
