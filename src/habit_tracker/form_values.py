"""Numbers as a front end's form gives them, read the same way by the window and the web app.

Each takes what the form holds (text from a box, or a JSON value from the web app)
and refuses what isn't a number with the domain's own message, so every front end
words it alike. The domain still checks the ranges.
"""

import math

from habit_tracker.domain import DAILY_GOAL_MUST_BE_POSITIVE, WEEKLY_TARGET_RANGE, HabitError


def weekly_target(value) -> int:
    """The Weekly target as a whole number; anything that isn't one gets the domain's range message."""
    if isinstance(value, bool):
        value = None
    try:
        return int(value)
    except (TypeError, ValueError):
        raise HabitError(WEEKLY_TARGET_RANGE) from None


def daily_goal(value) -> float | None:
    """The Daily goal as a number, or None when left blank; anything else gets the goal message."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        raise HabitError(DAILY_GOAL_MUST_BE_POSITIVE) from None


def amount(value) -> float:
    """An Entry's amount as a number; anything that isn't one becomes NaN, which the Tracker refuses."""
    if isinstance(value, bool):
        return math.nan
    try:
        return float(value)
    except (TypeError, ValueError):
        return math.nan
