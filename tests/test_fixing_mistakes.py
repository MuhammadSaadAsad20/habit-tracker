from datetime import datetime

from cli_helpers import run


def day(d, hour=9, minute=0):
    """A moment in January 2027; the 4th is a Monday."""
    return datetime(2027, 1, d, hour, minute)


def test_uncheck_removes_a_check_in_and_the_report_follows(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss", now=day(4))
    for d in (4, 5):
        run(tmp_path, capsys, "checkin Floss", now=day(d))

    code, _, _ = run(tmp_path, capsys, "uncheck Floss --day 2027-01-04", now=day(5))
    _, out, _ = run(tmp_path, capsys, "report", now=day(5))

    assert code == 0
    assert "[x] Floss  streak 1 day" in out


def test_uncheck_without_a_check_in_says_so(tmp_path, capsys):
    run(tmp_path, capsys, "add Floss", now=day(4))

    code, out, _ = run(tmp_path, capsys, "uncheck Floss", now=day(4))

    assert code == 0
    assert "no Check-in" in out


def test_entries_lists_a_days_entries_with_ids(tmp_path, capsys):
    run(tmp_path, capsys, "add Read --unit pages", now=day(4))
    run(tmp_path, capsys, "log Read 12", now=day(5, hour=21, minute=40))
    run(tmp_path, capsys, "log Read 8 --day 2027-01-05", now=day(6))
    run(tmp_path, capsys, "log Read 30", now=day(6))

    code, out, _ = run(tmp_path, capsys, "entries Read --day 2027-01-05", now=day(6))

    assert code == 0
    assert "#1  21:40  12 pages" in out
    assert "#2  --:--  8 pages" in out
    assert "30 pages" not in out


def test_unlog_removes_an_entry_and_the_report_follows(tmp_path, capsys):
    run(tmp_path, capsys, "add Read --unit pages --goal 20", now=day(4))
    run(tmp_path, capsys, "log Read 120", now=day(4))
    run(tmp_path, capsys, "log Read 12", now=day(4))

    code, _, _ = run(tmp_path, capsys, "unlog 1", now=day(4))
    _, out, _ = run(tmp_path, capsys, "report", now=day(4))

    assert code == 0
    assert "[ ] Read  12/20 pages  streak 0 days" in out


def test_unlog_with_an_unknown_id_is_refused(tmp_path, capsys):
    code, _, err = run(tmp_path, capsys, "unlog 99", now=day(4))

    assert code != 0
    assert "No Entry #99" in err


def test_entries_never_show_a_missing_unit_as_none(tmp_path, capsys):
    run(tmp_path, capsys, "add Read --unit pages", now=day(4))
    run(tmp_path, capsys, "log Read 5", now=day(5, hour=8))
    run(tmp_path, capsys, "edit Read --no-unit", now=day(5))

    _, out, _ = run(tmp_path, capsys, "entries Read", now=day(5))

    assert "#1  08:00  5" in out
    assert "None" not in out
