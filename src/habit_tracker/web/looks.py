"""A Habit's looks in the web app: its card colour and emoji. Presentation only, not domain.

Every Habit has looks: until one is chosen (ticket 04 adds the picker and the
`habit_looks` table), it gets a colour and emoji picked from fixed palettes by
its id, so Habits made with the CLI look good too and keep their looks.
"""

from typing import NamedTuple

# Saturated colours that carry white text; the JS tints them for cards not yet Done.
PALETTE = (
    "#E0435A",  # raspberry
    "#F2650A",  # tangerine
    "#16A34A",  # green
    "#0891B2",  # ocean
    "#3B6CF6",  # blue
    "#7C4DFF",  # violet
    "#DB2777",  # pink
    "#D97706",  # amber
)

EMOJIS = ("🌱", "📚", "💧", "🏃", "🧘", "🎯", "🍎", "💪", "🎨", "🦷", "😴", "🎵")


class Look(NamedTuple):
    colour: str
    emoji: str


def default_look(habit_id: int) -> Look:
    """The colour and emoji a Habit has until one is chosen, picked by its id."""
    return Look(PALETTE[(habit_id - 1) % len(PALETTE)], EMOJIS[(habit_id - 1) % len(EMOJIS)])
