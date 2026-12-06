"""The real window's amount box logs an Entry on Enter and clears itself."""

import tkinter
from datetime import datetime
from tkinter import ttk

import pytest

from cli_helpers import run
from habit_tracker.app import HabitWindow
from habit_tracker.view_model import TodayView

MONDAY = datetime(2027, 1, 4, 9, 0)


@pytest.fixture
def root():
    try:
        root = tkinter.Tk()
    except tkinter.TclError:
        pytest.skip("no display available")
    root.withdraw()
    yield root
    root.destroy()


def amount_boxes(window):
    return [widget for widget in window.report.winfo_children() if isinstance(widget, ttk.Entry)]


def add_buttons(window):
    return [
        widget
        for widget in window.report.winfo_children()
        if isinstance(widget, ttk.Button) and widget.cget("text") == "Add"
    ]


def test_measured_due_rows_get_an_amount_box_and_add_button_that_logs_on_enter(root, tmp_path, capsys):
    for command in ("add Meditate", "add Read --unit pages --goal 20"):
        run(tmp_path, capsys, command, now=MONDAY)
    view = TodayView(tmp_path / "habits.db", lambda: MONDAY)
    window = HabitWindow(root, view)
    root.update()

    assert len(amount_boxes(window)) == 1
    assert len(add_buttons(window)) == 1

    box = amount_boxes(window)[0]
    box.insert(0, "12")
    root.geometry("+-10000+-10000")  # key events need a mapped window; keep it off-screen
    root.deiconify()
    box.focus_force()
    root.update()
    box.event_generate("<Return>", when="tail")
    root.update()

    assert window.status.cget("text").startswith("Recorded an Entry of 12 pages for Read")
    assert amount_boxes(window)[0].get() == ""


def test_a_refused_amount_stays_in_the_box_and_shows_red(root, tmp_path, capsys):
    run(tmp_path, capsys, "add Read --unit pages", now=MONDAY)
    view = TodayView(tmp_path / "habits.db", lambda: MONDAY)
    window = HabitWindow(root, view)
    root.update()

    amount_boxes(window)[0].insert(0, "abc")
    add_buttons(window)[0].invoke()
    root.update()

    assert str(window.status.cget("foreground")) == "red3"
    assert amount_boxes(window)[0].get() == "abc"
