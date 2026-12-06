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


def test_a_schedule_change_applies_from_today_and_past_days_keep_the_old_one(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss --days mon,wed,fri", now=day(4))
    for d in (4, 6, 8):
        run(tmp_path, capsys, "checkin Floss", now=day(d))

    code, _, _ = run(tmp_path, capsys, "edit Floss --daily", now=day(11))
    run(tmp_path, capsys, "checkin Floss", now=day(11))
    _, tuesday, _ = run(tmp_path, capsys, "report", now=day(12))
    _, last_tuesday, _ = run(tmp_path, capsys, "report --day 2027-01-05", now=day(12))

    assert code == 0
    assert "[ ] Floss  streak 4 days" in section(tuesday, "Due")
    assert "Floss" in section(last_tuesday, "Not due")


def test_raising_the_daily_goal_today_does_not_undo_yesterday(tmp_path, capsys):
    run(tmp_path, capsys, "add Read --unit pages --goal 10", now=day(4))
    run(tmp_path, capsys, "log Read 10", now=day(4))

    run(tmp_path, capsys, "edit Read --goal 20", now=day(5))
    run(tmp_path, capsys, "log Read 15", now=day(5))
    _, monday, _ = run(tmp_path, capsys, "report --day 2027-01-04", now=day(5))
    _, tuesday, _ = run(tmp_path, capsys, "report", now=day(5))

    assert "[x] Read  10/10 pages" in monday
    assert "[ ] Read  15/20 pages  streak 1 day" in tuesday


def test_a_second_change_on_the_same_day_replaces_the_first(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss", now=day(4))

    first, _, _ = run(tmp_path, capsys, "edit Floss --days mon", now=day(5))
    second, _, _ = run(tmp_path, capsys, "edit Floss --days tue", now=day(5))
    _, out, _ = run(tmp_path, capsys, "report", now=day(5))

    assert first == 0 and second == 0
    assert "Floss" in section(out, "Due")


def test_removing_the_unit_stops_entries_and_drops_the_daily_goal(tmp_path, capsys):
    run(tmp_path, capsys, "add Read --unit pages --goal 20", now=day(4))

    run(tmp_path, capsys, "edit Read --no-unit", now=day(5))
    code, _, err = run(tmp_path, capsys, "log Read 5", now=day(5))
    _, out, _ = run(tmp_path, capsys, "report", now=day(5))

    assert code != 0 and "has no Unit" in err
    assert "pages" not in out


def test_a_daily_goal_can_be_removed_and_a_unit_added(tmp_path, capsys):
    run(tmp_path, capsys, "add Read --unit pages --goal 20", now=day(4))
    run(tmp_path, capsys, "add Run", now=day(4))

    run(tmp_path, capsys, "edit Read --no-goal", now=day(5))
    run(tmp_path, capsys, "edit Run --unit km --goal 5", now=day(5))
    run(tmp_path, capsys, "log Read 3", now=day(5))
    run(tmp_path, capsys, "log Run 5", now=day(5))
    _, out, _ = run(tmp_path, capsys, "report", now=day(5))

    assert "[x] Read  3 pages" in out
    assert "[x] Run  5/5 km" in out


def test_a_week_is_judged_by_the_target_in_force_on_its_last_day(tmp_path, capsys):
    run(tmp_path, capsys, "add Gym --weekly 3", now=day(4))
    for d in (4, 5):
        run(tmp_path, capsys, "checkin Gym", now=day(d))

    run(tmp_path, capsys, "edit Gym --weekly 2", now=day(7))
    run(tmp_path, capsys, "checkin Gym", now=day(12))
    _, out, _ = run(tmp_path, capsys, "report", now=day(12))

    assert "[x] Gym  1/2 this week  streak 1 week" in out


def test_edit_refuses_invalid_settings(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss", now=day(4))

    weekly, _, weekly_err = run(tmp_path, capsys, "edit Floss --weekly 9", now=day(4))
    goal, _, goal_err = run(tmp_path, capsys, "edit Floss --goal 3", now=day(4))
    both, _, _ = run(tmp_path, capsys, "edit Floss --weekly 2 --daily", now=day(4))
    unknown, _, unknown_err = run(tmp_path, capsys, "edit Nope --daily", now=day(4))

    assert weekly != 0 and "between 1 and 7" in weekly_err
    assert goal != 0 and "needs a Unit" in goal_err
    assert both != 0
    assert unknown != 0 and "No Habit named Nope" in unknown_err


def test_rename_keeps_history_and_streak(tmp_path, capsys):
    run(tmp_path, capsys, "add Read", now=day(4))
    for d in (4, 5):
        run(tmp_path, capsys, "checkin Read", now=day(d))

    code, _, _ = run(tmp_path, capsys, "edit Read --rename Reading", now=day(5))
    _, out, _ = run(tmp_path, capsys, "report", now=day(5))
    _, _, old_name_err = run(tmp_path, capsys, "checkin Read", now=day(5))

    assert code == 0
    assert "[x] Reading  streak 2 days" in out
    assert "No Habit named Read" in old_name_err


def test_rename_to_a_taken_name_is_refused(tmp_path, capsys):
    run(tmp_path, capsys, "add Read", now=day(4))
    run(tmp_path, capsys, "add Floss", now=day(4))

    code, _, err = run(tmp_path, capsys, "edit Read --rename FLOSS", now=day(4))

    assert code != 0
    assert "already exists" in err


def test_list_shows_each_habits_current_settings(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss", now=day(4))
    run(tmp_path, capsys, "add Read --days mon,wed,fri --unit pages --goal 20", now=day(4))
    run(tmp_path, capsys, "add Gym --weekly 3", now=day(4))
    run(tmp_path, capsys, "edit Floss --days tue,thu", now=day(5))

    code, out, _ = run(tmp_path, capsys, "list", now=day(5))

    assert code == 0
    assert "Floss  Tue, Thu" in out
    assert "Read  Mon, Wed, Fri  in pages, Daily goal 20" in out
    assert "Gym  Weekly target 3" in out


def test_list_with_no_habits_hints_at_add(tmp_path, capsys):
    _, out, _ = run(tmp_path, capsys, "list", now=day(4))

    assert "No Habits yet" in out


def test_switching_schedule_kind_is_allowed_and_the_report_still_works(tmp_path, capsys):
    run(tmp_path, capsys, "add Gym", now=day(4))
    for d in (4, 5, 6):
        run(tmp_path, capsys, "checkin Gym", now=day(d))

    code, _, _ = run(tmp_path, capsys, "edit Gym --weekly 2", now=day(12))
    report_code, out, _ = run(tmp_path, capsys, "report", now=day(12))

    assert code == 0 and report_code == 0
    assert "[ ] Gym  0/2 this week" in out


def test_an_edit_that_changes_nothing_says_so(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss", now=day(4))

    _, bare, _ = run(tmp_path, capsys, "edit Floss", now=day(5))
    _, same, _ = run(tmp_path, capsys, "edit Floss --daily", now=day(5))

    assert "Nothing to change for Floss" in bare
    assert "Nothing to change for Floss" in same
