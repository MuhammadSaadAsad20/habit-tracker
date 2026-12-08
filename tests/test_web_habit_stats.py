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


def test_a_weekly_target_rates_the_weeks_that_met_it(web, cli, clock):
    start = datetime(2027, 1, 4)  # A Monday.
    _at(clock, start)
    cli("add Gym --weekly 2")
    # Five Weeks running, each met on its Monday and Tuesday: a 5-Week Streak.
    for week in range(5):
        for offset in (0, 1):
            _at(clock, start + timedelta(weeks=week, days=offset))
            cli("checkin Gym")
    _at(clock, start + timedelta(weeks=5, days=2))  # Wednesday of Week 6, nothing done yet.

    stats = web.get("/api/habits/1/stats").json

    # The last 4 finished Weeks all met the target; this Week is still under way, so it isn't counted.
    assert stats["streak"]["current"] == 5
    assert stats["completion"] == {"done": 4, "due": 4, "rate": 1.0, "in_weeks": True}


def test_a_weekly_targets_short_week_counts_against_it_and_this_week_counts_once_met(web, cli, clock):
    start = datetime(2027, 1, 4)
    _at(clock, start)
    cli("add Gym --weekly 2")
    _at(clock, start + timedelta(days=1))
    cli("checkin Gym")                    # Week 1: only 1 of 2, a short Week.
    for offset in (7, 8):                 # Week 2: met.
        _at(clock, start + timedelta(days=offset))
        cli("checkin Gym")
    for offset in (14, 15):               # Week 3 (this Week): met already.
        _at(clock, start + timedelta(days=offset))
        cli("checkin Gym")

    completion = web.get("/api/habits/1/stats").json["completion"]

    assert completion == {"done": 2, "due": 3, "rate": 2 / 3, "in_weeks": True}


def test_a_weekdays_habit_rates_days(web, cli, clock):
    _at(clock, datetime(2027, 1, 4))
    cli("add Read")
    cli("checkin Read")

    assert web.get("/api/habits/1/stats").json["completion"]["in_weeks"] is False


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


def test_the_heatmap_gives_12_weeks_of_days_with_statuses(web, cli, clock):
    start = datetime(2027, 1, 4)  # A Monday.
    _at(clock, start)
    cli("add Run --days mon,tue,wed,thu --unit km --goal 5")
    cli("log Run 5")                       # Mon 4: Done
    _at(clock, start + timedelta(days=1))
    cli("log Run 2")                       # Tue 5: some, short of the goal
    _at(clock, start + timedelta(days=2))
    cli("archive Run")                     # Wed 6 and Thu 7: Archived
    _at(clock, start + timedelta(days=4))
    cli("restore Run")
    _at(clock, start + timedelta(days=7))
    cli("log Run 1")                       # Mon 11: some
    _at(clock, start + timedelta(days=8))  # Tue 12 is today, nothing yet

    heatmap = web.get("/api/habits/1/stats").json["heatmap"]
    days = heatmap["days"]
    status = {day["day"]: day["status"] for day in days}

    assert len(days) == 84
    assert (days[0]["day"], days[-1]["day"]) == ("2026-10-26", "2027-01-17")  # A Monday to this Sunday
    assert status["2027-01-03"] == "before"
    assert status["2027-01-04"] == "done"
    assert status["2027-01-05"] == "partial"
    assert status["2027-01-06"] == "archived"
    assert status["2027-01-07"] == "archived"
    assert status["2027-01-08"] == "not_due"
    assert status["2027-01-11"] == "partial"
    assert status["2027-01-12"] == "open"
    assert status["2027-01-13"] == "future"
    assert next(day for day in days if day["day"] == "2027-01-04")["label"] == "Mon 4 Jan: Done"


def test_a_due_day_left_undone_is_missed_and_a_day_done_when_not_due_is_still_done(web, cli, clock):
    start = datetime(2027, 1, 4)
    _at(clock, start)
    cli("add Swim --days mon")
    _at(clock, start + timedelta(days=2))
    cli("checkin Swim")                    # Wed 6: not due, but Done
    _at(clock, start + timedelta(days=8))

    status = {day["day"]: day["status"] for day in web.get("/api/habits/1/stats").json["heatmap"]["days"]}

    assert status["2027-01-04"] == "missed"
    assert status["2027-01-06"] == "done"
    assert status["2027-01-11"] == "missed"


def test_a_weekly_targets_undone_days_are_missed_only_in_a_week_that_fell_short(web, cli, clock):
    start = datetime(2027, 1, 4)
    _at(clock, start)
    cli("add Gym --weekly 2")
    for offset in (1, 3):                  # Week 1: Tue and Thu, target met
        _at(clock, start + timedelta(days=offset))
        cli("checkin Gym")
    _at(clock, start + timedelta(days=8))  # Week 2: nothing by Tue 12...
    cli("checkin Gym")
    _at(clock, start + timedelta(days=16))  # ...and only Tue 12 by its end; now Wed 20

    status = {day["day"]: day["status"] for day in web.get("/api/habits/1/stats").json["heatmap"]["days"]}

    assert [status[f"2027-01-0{d}"] for d in (4, 5, 6)] == ["not_due", "done", "not_due"]
    assert [status[f"2027-01-1{d}"] for d in (1, 2, 3)] == ["missed", "done", "missed"]
    assert [status["2027-01-18"], status["2027-01-20"]] == ["not_due", "open"]


def test_an_unknown_habit_has_no_stats(web, cli):
    cli("add Read")

    for url in ("/api/habits/99/stats", "/api/habits/Read/stats", "/api/habits/0/stats"):
        response = web.get(url)
        assert response.status == 404
        assert response.json == {"error": "No such Habit."}
