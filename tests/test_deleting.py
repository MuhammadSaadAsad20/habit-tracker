from datetime import datetime

from cli_helpers import run


def day(d, hour=9):
    """A moment in January 2027; the 4th is a Monday."""
    return datetime(2027, 1, d, hour, 0)


def test_delete_removes_the_habit_after_typing_its_name(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss", now=day(4))
    run(tmp_path, capsys, "add Read", now=day(4))

    code, out, _ = run(tmp_path, capsys, "delete Floss", now=day(5), stdin="floss\n")
    _, report, _ = run(tmp_path, capsys, "report", now=day(5))

    assert code == 0
    assert "Type the Habit's name to confirm" in out
    assert "Deleted Floss" in out
    assert "Floss" not in report
    assert "Read" in report


def test_delete_aborts_when_the_confirmation_does_not_match(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss", now=day(4))

    for typed in ("Flos\n", "\n", ""):
        code, _, err = run(tmp_path, capsys, "delete Floss", now=day(5), stdin=typed)
        assert code != 0
        assert "Nothing deleted" in err

    _, report, _ = run(tmp_path, capsys, "report", now=day(5))
    assert "Floss" in report


def test_a_deleted_habits_history_is_gone_and_its_name_is_free(tmp_path, capsys):
    run(tmp_path, capsys, "add Read --unit pages", now=day(4))
    run(tmp_path, capsys, "log Read 12", now=day(5))
    run(tmp_path, capsys, "checkin Read", now=day(5))
    run(tmp_path, capsys, "archive Read", now=day(5))

    run(tmp_path, capsys, "delete Read", now=day(5), stdin="Read\n")
    added, _, _ = run(tmp_path, capsys, "add Read --unit pages", now=day(5))
    _, report, _ = run(tmp_path, capsys, "report", now=day(5))
    _, entries, _ = run(tmp_path, capsys, "entries Read", now=day(5))

    assert added == 0
    assert "[ ] Read  0 pages  streak 0 days" in report
    assert "No Entries for Read" in entries


def test_deleting_an_unknown_habit_is_refused_without_asking(tmp_path, capsys):
    code, out, err = run(tmp_path, capsys, "delete Nope", now=day(4), stdin="Nope\n")

    assert code != 0
    assert "No Habit named Nope" in err
    assert "confirm" not in out
