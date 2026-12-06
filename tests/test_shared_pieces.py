"""Pieces the CLI and the window app share: domain rules, report text, database location."""

from datetime import date, time

import pytest

from habit_tracker.domain import HabitError, ReportLine, Tracker
from habit_tracker.report_text import progress_text, streak_text
from habit_tracker.schedule import ScheduleChoice, chosen_schedule, parse_weekdays
from habit_tracker.storage import Storage, default_db_path

MONDAY = date(2027, 1, 4)


@pytest.fixture
def tracker(tmp_path):
    storage = Storage(tmp_path / "habits.db")
    yield Tracker(storage)
    storage.close()


def test_adding_a_habit_with_no_weekdays_is_refused(tracker):
    with pytest.raises(HabitError, match=r"^Pick at least one day of the week\.$"):
        tracker.add_habit("Swim", MONDAY, weekdays=set())

    assert tracker.habit_settings(MONDAY) == []


def test_recording_an_entry_gives_its_id_and_message(tracker):
    tracker.add_habit("Read", MONDAY, unit="pages", daily_goal=20)
    tracker.record_entry("Read", 5, MONDAY, time(8, 0), MONDAY)

    recorded = tracker.record_entry("Read", 12, MONDAY, time(9, 0), MONDAY)

    assert recorded.message == "Recorded an Entry of 12 pages for Read on 2027-01-04."
    assert tracker.remove_entry(recorded.entry_id) == f"Removed Entry #{recorded.entry_id}."
    assert tracker.daily_report(MONDAY, MONDAY).due[0].total == 5


@pytest.mark.parametrize(
    "line, expected",
    [
        (ReportLine("Floss", done=False), ""),
        (ReportLine("Read", done=False, unit="pages", total=15, daily_goal=20), "15/20 pages"),
        (ReportLine("Run", done=True, unit="km", total=5.5), "5.5 km"),
        (ReportLine("Gym", done=False, weekly_target=3, done_this_week=1), "1/3 this week"),
        (
            ReportLine("Swim", done=False, unit="laps", total=4, daily_goal=10, weekly_target=2),
            "4/10 laps  0/2 this week",
        ),
    ],
)
def test_progress_text(line, expected):
    assert progress_text(line) == expected


@pytest.mark.parametrize(
    "streak, in_weeks, expected",
    [
        (0, False, "streak 0 days"),
        (1, False, "streak 1 day"),
        (2, False, "streak 2 days"),
        (1, True, "streak 1 week"),
        (3, True, "streak 3 weeks"),
    ],
)
def test_streak_text(streak, in_weeks, expected):
    line = ReportLine("Floss", done=True, streak=streak, streak_in_weeks=in_weeks)
    assert streak_text(line) == expected


def test_database_location_honours_the_environment_variable(tmp_path, monkeypatch):
    monkeypatch.setenv("HABIT_TRACKER_DB", str(tmp_path / "mine.db"))

    assert default_db_path() == tmp_path / "mine.db"


def test_database_location_falls_back_to_the_home_folder(tmp_path, monkeypatch):
    monkeypatch.delenv("HABIT_TRACKER_DB", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))

    assert default_db_path() == tmp_path / ".habit-tracker.db"


def test_adding_a_habit_says_it_was_added(tracker):
    assert tracker.add_habit("  Read ", MONDAY) == "Added Read."


@pytest.mark.parametrize(
    "choice, expected",
    [
        (ScheduleChoice.EVERY_DAY, (None, None)),
        (ScheduleChoice.ON_THESE_WEEKDAYS, ({1, 3}, None)),
        (ScheduleChoice.WEEKLY_TARGET, (None, 3)),
    ],
)
def test_each_schedule_choice_keeps_only_its_own_setting(choice, expected):
    assert chosen_schedule(choice, {1, 3}, 3) == expected


def test_weekdays_are_read_from_day_names():
    assert parse_weekdays("Mon, wednesday,fri") == {0, 2, 4}


def test_a_word_that_is_not_a_day_is_refused():
    with pytest.raises(ValueError, match=r"^'funday' is not a day of the week$"):
        parse_weekdays("mon,funday")
