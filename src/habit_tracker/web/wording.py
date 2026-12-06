"""App-friendly wording: domain messages that tell you to type a `habit` command, reworded for the app.

api.py passes every message it sends (a reply's "message" and an error's text)
through `for_the_app`, so each endpoint, today's and future ones, gets it.
Other messages pass through unchanged.
"""

import re

_REWORDINGS = (
    # Archiving: the Habits tab shows the Archived Habit with a Restore button.
    (re.compile(r" Restore it with: habit restore .+$"), ""),
    # Checking in or recording for an Archived Habit.
    (re.compile(r" Restore it first with: habit restore .+$"), " Restore it first in the Habits tab."),
    # An Entry for a Habit without a Unit.
    (re.compile(r" Use 'habit checkin .+' instead, or give it a Unit\.$"),
     " Tap its card to check it in instead, or give it a Unit in the Habits tab."),
)


def for_the_app(message: str) -> str:
    """The message with any `habit` command it names replaced by app wording."""
    for pattern, replacement in _REWORDINGS:
        message = pattern.sub(replacement, message)
    return message
