from datetime import datetime

from cli_helpers import run


def day(d, hour=9, minute=0):
    """A moment in January 2027; the 4th is a Monday."""
    return datetime(2027, 1, d, hour, minute)


def test_check_in_can_be_recorded_for_a_past_day(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss", now=day(4))

    code, out, _ = run(tmp_path, capsys, "checkin Floss --day 2027-01-05", now=day(6))
    _, report, _ = run(tmp_path, capsys, "report", now=day(6))

    assert code == 0
    assert "2027-01-05" in out
    assert "[ ] Floss  streak 1 day" in report


def test_check_in_for_a_future_day_is_refused(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss", now=day(4))

    code, _, err = run(tmp_path, capsys, "checkin Floss --day 2027-01-05", now=day(4))
    _, report, _ = run(tmp_path, capsys, "report", now=day(5))

    assert code != 0
    assert "future" in err
    assert "[ ] Floss" in report


def test_check_in_before_the_habit_was_created_is_refused(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss", now=day(5))

    code, _, err = run(tmp_path, capsys, "checkin Floss --day 2027-01-04", now=day(5))

    assert code != 0
    assert "before Floss was created" in err


def test_a_malformed_date_is_refused(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss", now=day(4))

    code, _, err = run(tmp_path, capsys, "checkin Floss --day 4/1/2027", now=day(4))

    assert code != 0
    assert "YYYY-MM-DD" in err


def test_report_for_a_past_day_shows_the_streak_as_it_stood_then(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss", now=day(4))
    for d in (4, 5, 6, 7):
        run(tmp_path, capsys, "checkin Floss", now=day(d))

    code, out, _ = run(tmp_path, capsys, "report --day 2027-01-05", now=day(7))

    assert code == 0
    assert "Daily Report for 2027-01-05" in out
    assert "[x] Floss  streak 2 days" in out


def test_report_for_a_future_day_is_refused(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss", now=day(4))

    code, _, err = run(tmp_path, capsys, "report --day 2027-01-05", now=day(4))

    assert code != 0
    assert "future" in err


def test_just_after_midnight_belongs_to_the_new_day(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss", now=day(4))

    run(tmp_path, capsys, "checkin Floss", now=day(5, hour=0, minute=30))
    _, monday, _ = run(tmp_path, capsys, "report --day 2027-01-04", now=day(5))
    _, tuesday, _ = run(tmp_path, capsys, "report", now=day(5))

    assert "[ ] Floss" in monday
    assert "[x] Floss" in tuesday


def test_backfilling_a_missed_day_repairs_the_streak(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss", now=day(4))
    for d in (4, 6):
        run(tmp_path, capsys, "checkin Floss", now=day(d))

    run(tmp_path, capsys, "checkin Floss --day 2027-01-05", now=day(6))
    _, out, _ = run(tmp_path, capsys, "report", now=day(6))

    assert "[x] Floss  streak 3 days" in out


def test_report_for_a_day_before_a_habit_existed_leaves_it_out(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss", now=day(4))
    run(tmp_path, capsys, "add Read", now=day(6))

    _, out, _ = run(tmp_path, capsys, "report --day 2027-01-05", now=day(6))

    assert "Floss" in out
    assert "Read" not in out


def test_bad_arguments_give_a_one_line_error(tmp_path, capsys):
    run(tmp_path, capsys, "add Read --unit pages", now=day(4))

    for command in ("checkin Read --day nope", "log Read 5 --time 25:99", "add Gym --weekly x"):
        code, _, err = run(tmp_path, capsys, command, now=day(4))
        assert code != 0
        assert len(err.strip().splitlines()) == 1, err
