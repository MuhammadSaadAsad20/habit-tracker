from datetime import datetime

from cli_helpers import run


def day(d, hour=9, minute=0):
    """A moment in January 2027; the 4th is a Monday."""
    return datetime(2027, 1, d, hour, minute)


def test_entries_are_summed_against_the_daily_goal(tmp_path, capsys):
    run(tmp_path, capsys, "add Read --unit pages --goal 20", now=day(4))

    code, _, _ = run(tmp_path, capsys, "log Read 5", now=day(4, hour=8))
    run(tmp_path, capsys, "log Read 7", now=day(4, hour=21))
    _, out, _ = run(tmp_path, capsys, "report", now=day(4, hour=22))

    assert code == 0
    assert "[ ] Read  12/20 pages" in out


def test_reaching_the_daily_goal_makes_the_habit_done(tmp_path, capsys):
    run(tmp_path, capsys, "add Read --unit pages --goal 20", now=day(4))

    run(tmp_path, capsys, "log Read 12", now=day(4))
    run(tmp_path, capsys, "log Read 8", now=day(4))
    _, out, _ = run(tmp_path, capsys, "report", now=day(4))

    assert "[x] Read  20/20 pages  streak 1 day" in out


def test_without_a_daily_goal_any_entry_makes_the_habit_done(tmp_path, capsys):
    run(tmp_path, capsys, "add Run --unit km", now=day(4))

    run(tmp_path, capsys, "log Run 3.5", now=day(4))
    _, out, _ = run(tmp_path, capsys, "report", now=day(4))

    assert "[x] Run  3.5 km  streak 1 day" in out


def test_a_check_in_makes_a_measured_habit_done_without_entries(tmp_path, capsys):
    run(tmp_path, capsys, "add Read --unit pages --goal 20", now=day(4))

    run(tmp_path, capsys, "checkin Read", now=day(4))
    _, out, _ = run(tmp_path, capsys, "report", now=day(4))

    assert "[x] Read  0/20 pages  streak 1 day" in out


def test_zero_and_negative_quantities_are_refused(tmp_path, capsys):
    run(tmp_path, capsys, "add Read --unit pages", now=day(4))

    for quantity in ("0", "-3"):
        code, _, err = run(tmp_path, capsys, f"log Read -- {quantity}", now=day(4))
        assert code != 0
        assert "greater than zero" in err

    _, out, _ = run(tmp_path, capsys, "report", now=day(4))
    assert "[ ] Read  0 pages" in out


def test_logging_a_habit_without_a_unit_is_refused_with_a_hint(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss", now=day(4))

    code, _, err = run(tmp_path, capsys, "log Floss 1", now=day(4))

    assert code != 0
    assert "Floss has no Unit" in err
    assert "checkin" in err


def test_a_daily_goal_without_a_unit_is_refused(tmp_path, capsys):
    code, _, err = run(tmp_path, capsys, "add Read --goal 20", now=day(4))
    _, out, _ = run(tmp_path, capsys, "report", now=day(4))

    assert code != 0
    assert "--unit" in err
    assert "Read" not in out


def test_entries_can_be_backfilled_with_or_without_a_time(tmp_path, capsys):
    run(tmp_path, capsys, "add Read --unit pages --goal 20", now=day(4))

    with_time, _, _ = run(tmp_path, capsys, "log Read 12 --day 2027-01-05 --time 21:40", now=day(6))
    without_time, _, _ = run(tmp_path, capsys, "log Read 8 --day 2027-01-05", now=day(6))
    _, out, _ = run(tmp_path, capsys, "report --day 2027-01-05", now=day(6))

    assert with_time == 0 and without_time == 0
    assert "[x] Read  20/20 pages" in out


def test_entries_follow_the_same_day_limits_as_check_ins(tmp_path, capsys):
    run(tmp_path, capsys, "add Read --unit pages", now=day(5))

    before, _, before_err = run(tmp_path, capsys, "log Read 5 --day 2027-01-04", now=day(5))
    future, _, future_err = run(tmp_path, capsys, "log Read 5 --day 2027-01-06", now=day(5))

    assert before != 0 and "before Read was created" in before_err
    assert future != 0 and "future" in future_err


def test_streak_of_a_measured_habit_counts_days_that_reached_the_daily_goal(tmp_path, capsys):
    run(tmp_path, capsys, "add Read --unit pages --goal 20", now=day(4))
    run(tmp_path, capsys, "log Read 25", now=day(4))
    run(tmp_path, capsys, "log Read 10", now=day(5))
    for d in (6, 7):
        run(tmp_path, capsys, "log Read 20", now=day(d))

    _, out, _ = run(tmp_path, capsys, "report", now=day(7))

    assert "[x] Read  20/20 pages  streak 2 days" in out


def test_quantities_that_are_not_finite_numbers_are_refused(tmp_path, capsys):
    run(tmp_path, capsys, "add Read --unit pages --goal 20", now=day(4))

    for quantity in ("nan", "inf"):
        code, _, err = run(tmp_path, capsys, f"log Read {quantity}", now=day(4))
        assert code == 1
        assert "greater than zero" in err

    _, out, _ = run(tmp_path, capsys, "report", now=day(4))
    assert "[ ] Read  0/20 pages" in out


def test_a_daily_goal_must_be_a_number_greater_than_zero(tmp_path, capsys):
    run(tmp_path, capsys, "add Read --unit pages --goal 20", now=day(4))

    for goal in ("0", "-3", "nan"):
        added, _, add_err = run(tmp_path, capsys, f"add Bad --unit x --goal={goal}", now=day(4))
        edited, _, edit_err = run(tmp_path, capsys, f"edit Read --goal={goal}", now=day(4))
        assert added == 1 and "Daily goal must be a number greater than zero" in add_err
        assert edited == 1 and "Daily goal must be a number greater than zero" in edit_err

    _, out, _ = run(tmp_path, capsys, "report", now=day(4))
    assert "Bad" not in out
    assert "[ ] Read  0/20 pages" in out


def section(out, title):
    """The lines of a Daily Report section, up to the next heading."""
    lines = out.splitlines()
    start = lines.index(title) + 1
    end = next((i for i in range(start, len(lines)) if not lines[i].startswith(" ")), len(lines))
    return "\n".join(lines[start:end])


def test_not_due_section_shows_what_was_recorded(tmp_path, capsys):
    run(tmp_path, capsys, "add Run --days mon --unit km --goal 5", now=day(4))
    run(tmp_path, capsys, "add Swim --days mon --unit laps", now=day(4))
    run(tmp_path, capsys, "add Gym --weekly 1", now=day(4))
    run(tmp_path, capsys, "log Run 2", now=day(5))
    run(tmp_path, capsys, "log Swim 3", now=day(5))
    run(tmp_path, capsys, "checkin Gym", now=day(4))

    _, out, _ = run(tmp_path, capsys, "report", now=day(5))
    not_due = section(out, "Not due")

    assert "  Run  2/5 km" in not_due and "Run  2/5 km (Done)" not in not_due
    assert "  Swim  3 laps (Done)" in not_due
    assert "  Gym  1/1 this week" in not_due
    assert "checked in" not in out


def test_recording_an_entry_confirms_it_in_glossary_terms(tmp_path, capsys):
    run(tmp_path, capsys, "add Read --unit pages", now=day(4))

    _, out, _ = run(tmp_path, capsys, "log Read 12", now=day(4))

    assert out.strip() == "Recorded an Entry of 12 pages for Read on 2027-01-04."
