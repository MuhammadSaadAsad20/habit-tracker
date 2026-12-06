from datetime import datetime

from cli_helpers import run


def day(d, hour=9):
    """A moment in January 2027; the 4th and 11th are Mondays."""
    return datetime(2027, 1, d, hour, 0)


def section(out, title):
    """The lines of a Daily Report section, up to the next heading."""
    lines = out.splitlines()
    start = lines.index(title) + 1
    end = next((i for i in range(start, len(lines)) if not lines[i].startswith(" ")), len(lines))
    return "\n".join(lines[start:end])


def test_weekly_target_habit_is_due_until_the_target_is_met(tmp_path, capsys):
    run(tmp_path, capsys, "add Gym --weekly 2", now=day(4))
    run(tmp_path, capsys, "checkin Gym", now=day(4))

    _, tuesday, _ = run(tmp_path, capsys, "report", now=day(5))
    run(tmp_path, capsys, "checkin Gym", now=day(5))
    _, tuesday_done, _ = run(tmp_path, capsys, "report", now=day(5))
    _, wednesday, _ = run(tmp_path, capsys, "report", now=day(6))

    assert "[ ] Gym  1/2 this week" in section(tuesday, "Due")
    assert "[x] Gym  2/2 this week" in section(tuesday_done, "Due")
    assert "Gym" in section(wednesday, "Not due")


def test_weekly_target_must_be_between_1_and_7(tmp_path, capsys):
    for target in ("0", "8"):
        code, _, err = run(tmp_path, capsys, f"add Gym --weekly {target}", now=day(4))
        assert code != 0
        assert "between 1 and 7" in err

    _, out, _ = run(tmp_path, capsys, "report", now=day(4))
    assert "Gym" not in out


def test_weekly_target_and_weekdays_together_are_refused(tmp_path, capsys):
    code, _, err = run(tmp_path, capsys, "add Gym --weekly 3 --days mon,wed", now=day(4))

    assert code != 0
    assert "not both" in err


def test_streak_counts_consecutive_weeks_that_met_the_target(tmp_path, capsys):
    run(tmp_path, capsys, "add Gym --weekly 2", now=day(4))
    for d in (5, 10, 11, 17, 18, 20):
        run(tmp_path, capsys, "checkin Gym", now=day(d))

    _, out, _ = run(tmp_path, capsys, "report", now=day(20))

    assert "[x] Gym  2/2 this week  streak 3 weeks" in out


def test_a_week_that_missed_the_target_breaks_the_streak(tmp_path, capsys):
    run(tmp_path, capsys, "add Gym --weekly 2", now=day(4))
    for d in (4, 5, 11, 18, 19):
        run(tmp_path, capsys, "checkin Gym", now=day(d))

    _, out, _ = run(tmp_path, capsys, "report", now=day(19))

    assert "[x] Gym  2/2 this week  streak 1 week" in out


def test_the_current_week_does_not_break_the_streak_before_it_ends(tmp_path, capsys):
    run(tmp_path, capsys, "add Gym --weekly 2", now=day(4))
    for d in (4, 5, 11, 12):
        run(tmp_path, capsys, "checkin Gym", now=day(d))

    _, out, _ = run(tmp_path, capsys, "report", now=day(20))

    assert "[ ] Gym  0/2 this week  streak 2 weeks" in out


def test_a_week_partly_before_creation_is_skipped_unless_met(tmp_path, capsys):
    run(tmp_path, capsys, "add Gym --weekly 2", now=day(8))
    for d in (8, 11, 12):
        run(tmp_path, capsys, "checkin Gym", now=day(d))

    _, out, _ = run(tmp_path, capsys, "report", now=day(12))

    assert "[x] Gym  2/2 this week  streak 1 week" in out
