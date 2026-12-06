"""Adding a Habit from the window's add form, through the view model."""

from datetime import datetime

import pytest

from cli_helpers import run
from habit_tracker.view_model import DAYS_A_WEEK, ON_THESE_WEEKDAYS, AddForm, TodayView

MONDAY = datetime(2027, 1, 4, 9, 0)


@pytest.fixture
def view(tmp_path):
    return TodayView(tmp_path / "habits.db", lambda: MONDAY)


@pytest.fixture
def habit_list(tmp_path, capsys):
    """What `habit list` shows for the view's database."""

    def list_habits():
        code, out, err = run(tmp_path, capsys, "list", now=MONDAY)
        assert code == 0, err
        return out

    return list_habits


def test_every_day_adds_a_daily_habit(view, habit_list):
    added = view.add_habit(AddForm(name="Meditate"))

    assert added is True
    assert habit_list() == "Habits\n  Meditate  daily\n"
    assert (view.status, view.status_is_error) == ("Added Meditate.", False)
    assert [row.name for row in view.due] == ["Meditate"]


def test_on_these_weekdays_adds_a_weekdays_habit(view, habit_list):
    view.add_habit(AddForm(name="Swim", schedule=ON_THESE_WEEKDAYS, weekdays=frozenset({1, 3})))

    assert habit_list() == "Habits\n  Swim  Tue, Thu\n"


def test_a_weekdays_habit_added_on_an_off_day_is_under_not_due(view):
    view.add_habit(AddForm(name="Swim", schedule=ON_THESE_WEEKDAYS, weekdays=frozenset({1, 3})))

    assert view.due == []
    assert [row.name for row in view.not_due] == ["Swim"]


def test_days_a_week_adds_a_weekly_target_habit(view, habit_list):
    view.add_habit(AddForm(name="Gym", schedule=DAYS_A_WEEK, weekly_target="3"))

    assert habit_list() == "Habits\n  Gym  Weekly target 3\n"


def test_a_unit_and_daily_goal_make_a_measured_habit(view, habit_list):
    view.add_habit(AddForm(name="Read", unit="pages", daily_goal="20"))

    assert habit_list() == "Habits\n  Read  daily  in pages, Daily goal 20\n"
    assert view.due[0].progress == "0/20 pages"


def test_blank_unit_and_goal_boxes_leave_the_habit_unmeasured(view, habit_list):
    view.add_habit(AddForm(name="Floss", unit="  ", daily_goal=""))

    assert habit_list() == "Habits\n  Floss  daily\n"


@pytest.mark.parametrize(
    "form, message",
    [
        (AddForm(name="  "), "A Habit's name can't be blank."),
        (AddForm(name="meditate"), "A Habit named Meditate already exists."),
        (AddForm(name="Swim", schedule=ON_THESE_WEEKDAYS), "Pick at least one day of the week."),
        (AddForm(name="Gym", schedule=DAYS_A_WEEK, weekly_target="0"), "A Weekly target must be between 1 and 7."),
        (AddForm(name="Gym", schedule=DAYS_A_WEEK, weekly_target="8"), "A Weekly target must be between 1 and 7."),
        (AddForm(name="Read", unit="pages", daily_goal="0"), "A Daily goal must be a number greater than zero."),
    ],
)
def test_invalid_input_is_refused_with_the_domains_message_and_adds_nothing(view, habit_list, form, message):
    view.add_habit(AddForm(name="Meditate"))

    added = view.add_habit(form)

    assert added is False
    assert (view.status, view.status_is_error) == (message, True)
    assert habit_list() == "Habits\n  Meditate  daily\n"


@pytest.mark.parametrize(
    "form, message",
    [
        (AddForm(name="Gym", schedule=DAYS_A_WEEK, weekly_target=""), "A Weekly target must be between 1 and 7."),
        (AddForm(name="Gym", schedule=DAYS_A_WEEK, weekly_target="two"), "A Weekly target must be between 1 and 7."),
        (AddForm(name="Read", unit="pages", daily_goal="lots"), "A Daily goal must be a number greater than zero."),
    ],
)
def test_text_that_is_not_a_number_is_refused_with_the_domains_message(view, habit_list, form, message):
    added = view.add_habit(form)

    assert added is False
    assert (view.status, view.status_is_error) == (message, True)
    assert view.is_empty
