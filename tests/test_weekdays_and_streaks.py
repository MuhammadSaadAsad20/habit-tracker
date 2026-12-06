from datetime import datetime

from cli_helpers import run


def day(d, hour=9):
    """A moment in January 2027; the 4th is a Monday."""
    return datetime(2027, 1, d, hour, 0)


def section(out, title):
    """The lines of a Daily Report section, up to the next heading."""
    lines = out.splitlines()
    start = lines.index(title) + 1
    end = next((i for i in range(start, len(lines)) if not lines[i].startswith(" ")), len(lines))
    return "\n".join(lines[start:end])


def test_habit_not_due_today_is_listed_under_not_due(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss --days mon,wed,fri", now=day(4))

    _, out, _ = run(tmp_path, capsys, "report", now=day(5))

    assert "Floss" not in section(out, "Due")
    assert "Floss" in section(out, "Not due")


def test_streak_counts_consecutive_done_days(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss", now=day(4))
    for d in (4, 5, 6):
        run(tmp_path, capsys, "checkin Floss", now=day(d))

    _, out, _ = run(tmp_path, capsys, "report", now=day(6))

    assert "[x] Floss  streak 3 days" in out


def test_a_missed_due_day_resets_the_streak(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss", now=day(4))
    for d in (4, 6, 7):
        run(tmp_path, capsys, "checkin Floss", now=day(d))

    _, out, _ = run(tmp_path, capsys, "report", now=day(7))

    assert "[x] Floss  streak 2 days" in out


def test_days_not_due_are_skipped_across_a_weekend(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss --days mon,wed,fri", now=day(4))
    for d in (4, 6, 8, 11):
        run(tmp_path, capsys, "checkin Floss", now=day(d))

    _, out, _ = run(tmp_path, capsys, "report", now=day(11))

    assert "[x] Floss  streak 4 days" in out


def test_today_does_not_break_the_streak_before_it_is_over(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss", now=day(4))
    for d in (4, 5):
        run(tmp_path, capsys, "checkin Floss", now=day(d))

    _, out, _ = run(tmp_path, capsys, "report", now=day(6, hour=8))

    assert "[ ] Floss  streak 2 days" in out


def test_check_in_on_a_day_not_due_is_shown_but_does_not_count(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss --days mon,wed,fri", now=day(4))
    for d in (4, 5, 6):
        code, _, _ = run(tmp_path, capsys, "checkin Floss", now=day(d))
        assert code == 0

    _, tuesday, _ = run(tmp_path, capsys, "report", now=day(5))
    _, wednesday, _ = run(tmp_path, capsys, "report", now=day(6))

    assert "Floss (checked in)" in section(tuesday, "Not due")
    assert "[x] Floss  streak 2 days" in wednesday


def test_an_invalid_day_name_is_refused(tmp_path, capsys):
    code, _, err = run(tmp_path, capsys, "add Floss --days mon,funday")
    _, out, _ = run(tmp_path, capsys, "report")

    assert code != 0
    assert "funday" in err
    assert "Floss" not in out
