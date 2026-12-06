import shlex
from datetime import datetime

from habit_tracker.cli import main

MONDAY = datetime(2027, 1, 4, 9, 0)


def run(tmp_path, capsys, command, now=MONDAY):
    code = main(shlex.split(command), now=now, db_path=tmp_path / "habits.db")
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def test_added_habit_appears_in_report_as_not_done(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss")

    code, out, _ = run(tmp_path, capsys, "report")

    assert code == 0
    assert "2027-01-04" in out
    assert "[ ] Floss" in out


def test_check_in_marks_habit_done_in_report(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss")

    code, _, _ = run(tmp_path, capsys, "checkin Floss")
    _, out, _ = run(tmp_path, capsys, "report")

    assert code == 0
    assert "[x] Floss" in out


def test_adding_a_name_already_taken_in_any_case_is_refused(tmp_path, capsys):
    run(tmp_path, capsys, "add Read")

    code, _, err = run(tmp_path, capsys, "add read")
    _, out, _ = run(tmp_path, capsys, "report")

    assert code != 0
    assert "already" in err
    assert out.count("Read") + out.count("read") == 1


def test_check_in_on_an_unknown_habit_is_refused(tmp_path, capsys):
    code, _, err = run(tmp_path, capsys, "checkin Floss")

    assert code != 0
    assert "No Habit named Floss" in err


def test_habits_are_found_by_name_ignoring_case(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss")

    code, _, _ = run(tmp_path, capsys, "checkin FLOSS")
    _, out, _ = run(tmp_path, capsys, "report")

    assert code == 0
    assert "[x] Floss" in out


def test_second_check_in_on_the_same_day_changes_nothing(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss")
    run(tmp_path, capsys, "checkin Floss")

    code, out, _ = run(tmp_path, capsys, "checkin Floss")

    assert code == 0
    assert "already checked in" in out


def test_report_with_no_habits_hints_at_add(tmp_path, capsys):
    code, out, _ = run(tmp_path, capsys, "report")

    assert code == 0
    assert "No Habits yet" in out
    assert "habit add" in out


def test_every_command_has_help(tmp_path, capsys):
    for command in ["add", "checkin", "report"]:
        code, out, _ = run(tmp_path, capsys, f"{command} --help")

        assert code == 0
        assert f"habit {command}" in out
