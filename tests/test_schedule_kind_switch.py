from datetime import datetime

from cli_helpers import run


def day(d, hour=9):
    """A moment in January 2027; the 4th, 11th and 18th are Mondays."""
    return datetime(2027, 1, d, hour, 0)


def test_switching_to_a_weekly_target_counts_weeks_only_from_the_switch(tmp_path, capsys):
    run(tmp_path, capsys, "add Gym", now=day(4))
    for d in (4, 5, 6, 7, 8):
        run(tmp_path, capsys, "checkin Gym", now=day(d))

    run(tmp_path, capsys, "edit Gym --weekly 2", now=day(11))
    for d in (11, 12):
        run(tmp_path, capsys, "checkin Gym", now=day(d))
    _, after, _ = run(tmp_path, capsys, "report", now=day(12))
    _, before, _ = run(tmp_path, capsys, "report --day 2027-01-08", now=day(12))

    assert "[x] Gym  2/2 this week  streak 1 week" in after
    assert "[x] Gym  streak 5 days" in before


def test_switching_to_weekdays_counts_days_only_from_the_switch(tmp_path, capsys):
    run(tmp_path, capsys, "add Gym --weekly 2", now=day(4))
    for d in (4, 5, 11, 12):
        run(tmp_path, capsys, "checkin Gym", now=day(d))

    run(tmp_path, capsys, "edit Gym --daily", now=day(18))
    for d in (18, 19):
        run(tmp_path, capsys, "checkin Gym", now=day(d))
    _, after, _ = run(tmp_path, capsys, "report", now=day(19))
    _, before, _ = run(tmp_path, capsys, "report --day 2027-01-12", now=day(19))

    assert "[x] Gym  streak 2 days" in after
    assert "[x] Gym  2/2 this week  streak 2 weeks" in before
