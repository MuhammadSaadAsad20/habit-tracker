from datetime import datetime

from cli_helpers import run


def day(d, hour=9):
    """A moment in January 2027; the 4th, 11th, 18th and 25th are Mondays."""
    return datetime(2027, 1, d, hour, 0)


def test_archived_habit_is_hidden_from_the_report_until_restored(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss", now=day(4))
    run(tmp_path, capsys, "add Read", now=day(4))

    archived, _, _ = run(tmp_path, capsys, "archive Floss", now=day(5))
    _, while_archived, _ = run(tmp_path, capsys, "report", now=day(6))
    restored, _, _ = run(tmp_path, capsys, "restore Floss", now=day(7))
    _, after, _ = run(tmp_path, capsys, "report", now=day(7))

    assert archived == 0 and restored == 0
    assert "Floss" not in while_archived
    assert "Read" in while_archived
    assert "[ ] Floss" in after


def test_archiving_twice_or_restoring_an_active_habit_says_so(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss", now=day(4))

    _, not_archived, _ = run(tmp_path, capsys, "restore Floss", now=day(4))
    run(tmp_path, capsys, "archive Floss", now=day(4))
    _, already, _ = run(tmp_path, capsys, "archive Floss", now=day(5))

    assert "Floss isn't Archived" in not_archived
    assert "Floss is already Archived" in already


def test_recording_on_an_archived_habit_is_refused_with_a_hint(tmp_path, capsys):
    run(tmp_path, capsys, "add Read --unit pages", now=day(4))
    run(tmp_path, capsys, "archive Read", now=day(5))

    checkin, _, checkin_err = run(tmp_path, capsys, "checkin Read", now=day(6))
    log, _, log_err = run(tmp_path, capsys, "log Read 5", now=day(6))

    assert checkin != 0 and "habit restore Read" in checkin_err
    assert log != 0 and "habit restore Read" in log_err


def test_an_archived_habit_keeps_its_name(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss", now=day(4))
    run(tmp_path, capsys, "archive Floss", now=day(5))

    code, _, err = run(tmp_path, capsys, "add floss", now=day(6))

    assert code != 0
    assert "already exists" in err


def test_a_weekdays_streak_resumes_where_it_left_off_after_restore(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss", now=day(4))
    for d in (4, 5, 6):
        run(tmp_path, capsys, "checkin Floss", now=day(d))

    run(tmp_path, capsys, "archive Floss", now=day(7))
    run(tmp_path, capsys, "restore Floss", now=day(12))
    run(tmp_path, capsys, "checkin Floss", now=day(12))
    _, out, _ = run(tmp_path, capsys, "report", now=day(12))

    assert "[x] Floss  streak 4 days" in out


def test_a_partly_archived_week_that_missed_its_target_is_skipped(tmp_path, capsys):
    run(tmp_path, capsys, "add Gym --weekly 2", now=day(4))
    for d in (4, 5, 11):
        run(tmp_path, capsys, "checkin Gym", now=day(d))
    run(tmp_path, capsys, "archive Gym", now=day(13))
    run(tmp_path, capsys, "restore Gym", now=day(18))
    for d in (18, 19):
        run(tmp_path, capsys, "checkin Gym", now=day(d))

    _, out, _ = run(tmp_path, capsys, "report", now=day(19))

    assert "[x] Gym  2/2 this week  streak 2 weeks" in out


def test_a_partly_archived_week_that_met_its_target_extends_the_streak(tmp_path, capsys):
    run(tmp_path, capsys, "add Gym --weekly 2", now=day(4))
    for d in (4, 5, 11, 12):
        run(tmp_path, capsys, "checkin Gym", now=day(d))
    run(tmp_path, capsys, "archive Gym", now=day(13))
    run(tmp_path, capsys, "restore Gym", now=day(18))
    for d in (18, 19):
        run(tmp_path, capsys, "checkin Gym", now=day(d))

    _, out, _ = run(tmp_path, capsys, "report", now=day(19))

    assert "[x] Gym  2/2 this week  streak 3 weeks" in out


def test_a_past_report_respects_when_the_habit_was_archived(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss", now=day(4))
    run(tmp_path, capsys, "archive Floss", now=day(6))
    run(tmp_path, capsys, "restore Floss", now=day(8))

    _, before, _ = run(tmp_path, capsys, "report --day 2027-01-05", now=day(9))
    _, during, _ = run(tmp_path, capsys, "report --day 2027-01-07", now=day(9))
    _, after, _ = run(tmp_path, capsys, "report --day 2027-01-08", now=day(9))

    assert "Floss" in before
    assert "Floss" not in during
    assert "Floss" in after


def test_list_shows_archived_habits_separately(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss", now=day(4))
    run(tmp_path, capsys, "add Read", now=day(4))
    run(tmp_path, capsys, "archive Floss", now=day(5))

    _, out, _ = run(tmp_path, capsys, "list", now=day(5))

    lines = out.splitlines()
    assert lines.index("Archived") > lines.index("  Read  daily")
    assert "  Floss  daily" in lines[lines.index("Archived"):]
