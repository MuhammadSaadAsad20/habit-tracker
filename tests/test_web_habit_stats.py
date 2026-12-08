"""The Habit detail screen's stats: GET /api/habits/<id>/stats (premium ticket 05).

Computed from the domain's rules (Done, due, Archived), so they agree with the Daily Report.
"""

from datetime import datetime, timedelta

from web_helpers import cli, clock, db_path, web  # noqa: F401  (pytest fixtures)

# MONDAY in web_helpers is Monday 4 Jan 2027.


def _at(clock, day: datetime) -> None:
    clock.now = day.replace(hour=9)


def test_the_current_streak_equals_the_reports(web, cli, clock):
    start = datetime(2027, 1, 4)
    _at(clock, start)
    cli("add Read")
    for offset in range(4):
        _at(clock, start + timedelta(days=offset))
        cli("checkin Read")
    _at(clock, start + timedelta(days=4))

    stats = web.get("/api/habits/1/stats").json
    card = web.get("/api/report").json["due"][0]

    assert stats["streak"]["current"] == card["streak_count"] == 4


def test_the_best_streak_survives_a_break(web, cli, clock):
    start = datetime(2027, 1, 4)
    _at(clock, start)
    cli("add Read")
    # Done 5 Days running, missed one, then Done 2 Days.
    for offset in (0, 1, 2, 3, 4, 6, 7):
        _at(clock, start + timedelta(days=offset))
        cli("checkin Read")

    streak = web.get("/api/habits/1/stats").json["streak"]

    assert (streak["current"], streak["best"]) == (2, 5)


def test_the_best_streak_of_a_weekly_target_counts_weeks(web, cli, clock):
    start = datetime(2027, 1, 4)
    _at(clock, start)
    cli("add Gym --weekly 2")
    # Weeks 1 and 2 met, week 3 missed, week 4 met; now in week 5.
    for offset in (0, 1, 7, 8, 21, 22):
        _at(clock, start + timedelta(days=offset))
        cli("checkin Gym")
    _at(clock, start + timedelta(days=28))

    streak = web.get("/api/habits/1/stats").json["streak"]

    assert (streak["current"], streak["best"], streak["in_weeks"]) == (1, 2, True)


def test_the_completion_rate_counts_only_the_last_30_due_days(web, cli, clock):
    start = datetime(2027, 1, 4)  # A Monday.
    _at(clock, start)
    cli("add Swim --days mon,wed,fri")
    # 12 Weeks of Mon/Wed/Fri: 36 due Days. Done on every Monday, and on a Saturday (not due).
    for week in range(12):
        _at(clock, start + timedelta(weeks=week))
        cli("checkin Swim")
    _at(clock, start + timedelta(weeks=11, days=5))
    cli("checkin Swim")
    _at(clock, start + timedelta(weeks=11, days=6))  # The last Sunday.

    completion = web.get("/api/habits/1/stats").json["completion"]

    # The last 30 due Days are the last 10 Weeks' Mon/Wed/Fri: 10 Mondays Done.
    assert (completion["done"], completion["due"]) == (10, 30)
    assert completion["rate"] == 10 / 30


def test_a_young_habit_rates_the_due_days_it_has_and_today_only_once_done(web, cli, clock):
    start = datetime(2027, 1, 4)
    _at(clock, start)
    cli("add Read")
    cli("checkin Read")
    _at(clock, start + timedelta(days=2))  # Tuesday missed; today not done yet.

    completion = web.get("/api/habits/1/stats").json["completion"]
    assert (completion["done"], completion["due"]) == (1, 2)

    cli("checkin Read")
    completion = web.get("/api/habits/1/stats").json["completion"]
    assert (completion["done"], completion["due"]) == (2, 3)


def test_archived_days_are_not_counted(web, cli, clock):
    start = datetime(2027, 1, 4)
    _at(clock, start)
    cli("add Read")
    cli("checkin Read")
    _at(clock, start + timedelta(days=1))
    cli("archive Read")
    _at(clock, start + timedelta(days=5))
    cli("restore Read")
    cli("checkin Read")

    stats = web.get("/api/habits/1/stats").json

    # Tue to Fri were Archived: neither due nor missed, and the Streak carries on.
    assert (stats["completion"]["done"], stats["completion"]["due"]) == (2, 2)
    assert stats["streak"]["current"] == 2
