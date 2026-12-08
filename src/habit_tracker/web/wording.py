"""App wording: the web app's messages, with friendly dates and amounts and no `habit` commands.

The domain words its messages for the CLI ("Checked in Gym on 2027-01-04.",
"Removed Entry #25."). The app says "Gym done · today" and "Removed 15 pages
from Read": no database ids, no ISO dates, no commands to type.

- `for_the_app(message, today)` rewords a domain message. api.py passes every
  message it sends (a reply's "message" and an error's text) through it without
  `today`, so dates become short dates ("Tue 5 Jan"); routes that know today pass
  it first, so recent Days read "today" and "yesterday". Rewording twice is harmless.
- `entry_recorded` and `entry_removed` word Entries from what the route knows,
  so the amount is exact.
"""

import re
from collections.abc import Callable
from datetime import date, timedelta

from habit_tracker.domain import DAILY_GOAL_MUST_BE_POSITIVE, PICK_A_WEEKDAY, WEEKLY_TARGET_RANGE

_ISO_DAY = r"(?P<day>\d{4}-\d{2}-\d{2})"

_REWORDINGS = (
    # Archiving: the Habits tab shows the Archived Habit with a Restore button.
    (re.compile(r" Restore it with: habit restore .+$"), ""),
    # Checking in or recording for an Archived Habit.
    (re.compile(r" Restore it first with: habit restore .+$"), " Restore it first in the Habits tab."),
    # An Entry for a Habit without a Unit.
    (re.compile(r" Use 'habit checkin .+' instead, or give it a Unit\.$"),
     " Tap its card to check it in instead, or give it a Unit in the Habits tab."),
)

# Dated domain messages, reworded whole: (pattern, wording with {name} and {when}).
_DATED = (
    (re.compile(rf"Checked in (?P<name>.+) on {_ISO_DAY}\."), "{name} done · {when}"),
    (re.compile(rf"(?P<name>.+) was already checked in on {_ISO_DAY}\."), "{name} was already done · {when}"),
    (re.compile(rf"Removed the Check-in for (?P<name>.+) on {_ISO_DAY}\."), "{name} unchecked · {when}"),
    (re.compile(rf"(?P<name>.+) had no Check-in on {_ISO_DAY}\."), "{name} had no Check-in · {when}"),
    (re.compile(rf"Updated (?P<name>.+) from {_ISO_DAY}\."), "Updated {name}"),
)

_ANY_ISO_DAY = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")

# Refusals of the Add / Edit form, by the field they are about (the names the form sends).
_FIELDS = (
    (re.compile(r"^A Habit's name can't be blank\.$"), "name"),
    (re.compile(r"^A Habit named .+ already exists\.$"), "name"),
    (re.compile(rf"^{re.escape(PICK_A_WEEKDAY)}$"), "weekdays"),
    (re.compile(rf"^{re.escape(WEEKLY_TARGET_RANGE)}$"), "weekly_target"),
    (re.compile(rf"^{re.escape(DAILY_GOAL_MUST_BE_POSITIVE)}$"), "daily_goal"),
    (re.compile(r"^A Daily goal needs a Unit"), "unit"),
    (re.compile(r"^Pick a Schedule"), "schedule"),
    (re.compile(r"^Pick (a colour from the colour|an icon from the icon) picker\.$|^Pick one emoji\.$"), "look"),
)


def for_the_app(message: str, today: date | None = None) -> str:
    """The message in app wording: commands replaced, dates friendly."""
    for pattern, replacement in _REWORDINGS:
        message = pattern.sub(replacement, message)
    for pattern, wording in _DATED:
        found = pattern.fullmatch(message)
        if found:
            when = friendly_day(date.fromisoformat(found["day"]), today)
            return wording.format(name=found["name"], when=when)
    return _ANY_ISO_DAY.sub(_friendly_match(today), message)


def field_of(message: str) -> str | None:
    """The Add / Edit form field a refusal is about, so the form can show it there; None for others."""
    return next((field for pattern, field in _FIELDS if pattern.search(message)), None)


def entry_recorded(amount: float, unit: str, habit_name: str, day: date, today: date) -> str:
    """Such as "Recorded 12 pages for Read · today"."""
    return f"Recorded {friendly_amount(amount)} {unit} for {habit_name} · {friendly_day(day, today)}"


def entry_removed(amount: float, unit: str | None, habit_name: str) -> str:
    """Such as "Removed 15 pages from Read"."""
    quantity = f"{friendly_amount(amount)} {unit}" if unit else friendly_amount(amount)
    return f"Removed {quantity} from {habit_name}"


def friendly_day(day: date, today: date | None = None) -> str:
    """ "today", "yesterday", or a short date such as "Wed 2 Dec" (with the year when it isn't this year).

    Without `today`, always the short date, without a year."""
    if today is not None:
        if day == today:
            return "today"
        if day == today - timedelta(days=1):
            return "yesterday"
    text = f"{day:%a} {day.day} {day:%b}"
    return f"{text} {day.year}" if today is not None and day.year != today.year else text


def friendly_amount(amount: float) -> str:
    """An amount as people write it: "15", "12.5", "1,500,000" (never "1.5e+06")."""
    if float(amount).is_integer():
        return f"{int(amount):,}"
    return f"{amount:,.3f}".rstrip("0").rstrip(".")


def _friendly_match(today: date | None) -> Callable[[re.Match], str]:
    def replace(found: re.Match) -> str:
        try:
            return friendly_day(date.fromisoformat(found[0]), today)
        except ValueError:
            return found[0]

    return replace
