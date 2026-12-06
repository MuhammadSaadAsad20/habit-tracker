"""The real Tkinter window builds, draws once and closes."""

from datetime import datetime

from cli_helpers import run
from habit_tracker.app import HabitWindow
from habit_tracker.view_model import TodayView


def test_the_window_draws_todays_report(root, tmp_path, capsys):
    now = datetime(2027, 1, 4, 9, 0)
    for command in ("add Meditate", "add Read --unit pages --goal 20", "add Swim --days tue"):
        run(tmp_path, capsys, command, now=now)
    view = TodayView(tmp_path / "habits.db", lambda: now)

    HabitWindow(root, view)
    root.update()

    assert root.title() == "Habit Tracker"


def test_the_window_draws_with_no_habits(root, tmp_path):
    HabitWindow(root, TodayView(tmp_path / "habits.db"))
    root.update()
