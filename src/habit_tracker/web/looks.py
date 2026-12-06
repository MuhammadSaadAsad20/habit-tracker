"""A Habit's looks in the web app: its card colour and emoji. Presentation only, not domain.

Every Habit has looks. A colour or emoji chosen in the app's pickers is kept in
the `habit_looks` table; until one is chosen, each gets one picked from fixed
palettes by the Habit's id, so Habits made with the CLI look good too and keep
their looks. The pickers offer `PALETTE` and `PICKER_EMOJIS`, and lead with
emojis that suit the name being typed (`suggested_emojis`).
"""

import re
from typing import NamedTuple

from habit_tracker.domain import HabitError
from habit_tracker.storage import Storage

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

COLOUR_NAMES = ("Raspberry", "Tangerine", "Green", "Ocean", "Blue", "Violet", "Pink", "Amber")

EMOJIS = ("🌱", "📚", "💧", "🏃", "🧘", "🎯", "🍎", "💪", "🎨", "🦷", "😴", "🎵")

# What the emoji picker offers, in labelled groups.
PICKER_EMOJIS = (
    ("Move", ("🏃", "🚶", "🚴", "🏊", "🧘", "🤸", "💪", "🏋️", "⚽", "🎾", "🥾", "🧗")),
    ("Health", ("💧", "🍎", "🥗", "🥦", "💊", "🦷", "😴", "🛌", "🚭", "🍵", "🧴", "❤️")),
    ("Mind", ("📚", "✍️", "📝", "🧠", "🎓", "🗣️", "🧩", "🙏", "📵", "🌞", "🌙", "😊")),
    ("Make", ("🎨", "🎵", "🎸", "🎹", "📷", "🧶", "🍳", "💻", "🌱", "🪴", "🧹", "🧺")),
    ("Life", ("🎯", "💰", "📞", "💌", "🐶", "🐱", "👪", "🤝", "📅", "⏰", "⭐", "✨")),
)

# Name words (matched at the start of a word, ignoring case) and the emojis that suit them.
SUGGESTIONS = (
    (("run", "jog"), "🏃"),
    (("walk", "steps", "hike"), "🚶"),
    (("cycl", "bike", "ride"), "🚴"),
    (("swim",), "🏊"),
    (("medit", "yoga", "breath", "calm"), "🧘"),
    (("stretch",), "🤸"),
    (("gym", "lift", "push", "workout", "exercis", "train", "plank", "squat"), "💪"),
    (("water", "drink", "hydrat"), "💧"),
    (("fruit", "eat", "veg", "apple"), "🍎"),
    (("salad", "meal", "cook"), "🥗"),
    (("vitamin", "pill", "medic", "tablet"), "💊"),
    (("floss", "teeth", "tooth", "brush"), "🦷"),
    (("sleep", "bed", "nap"), "😴"),
    (("smok",), "🚭"),
    (("tea",), "🍵"),
    (("read", "book", "page", "chapter"), "📚"),
    (("writ", "journal", "diary", "blog"), "✍️"),
    (("study", "learn", "course", "lesson", "homework"), "🎓"),
    (("language", "spanish", "french", "german", "duolingo", "word"), "🗣️"),
    (("pray", "grat", "thank"), "🙏"),
    (("phone", "screen", "social"), "📵"),
    (("draw", "paint", "sketch", "art"), "🎨"),
    (("music", "sing", "song", "piano", "practis", "practic"), "🎵"),
    (("guitar",), "🎸"),
    (("photo",), "📷"),
    (("knit", "crochet", "sew"), "🧶"),
    (("code", "coding", "program"), "💻"),
    (("plant", "garden"), "🪴"),
    (("clean", "tidy", "chore", "dish"), "🧹"),
    (("laundry",), "🧺"),
    (("save", "saving", "budget", "money", "spend"), "💰"),
    (("call", "mum", "mom", "dad", "family", "friend"), "📞"),
    (("dog", "walkies"), "🐶"),
    (("cat",), "🐱"),
    (("plan", "goal", "focus"), "🎯"),
    (("wake", "morning", "early"), "⏰"),
)

_COLOUR = re.compile(r"^#[0-9A-Fa-f]{6}$")


class Look(NamedTuple):
    colour: str
    emoji: str


def default_look(habit_id: int) -> Look:
    """The colour and emoji a Habit has until one is chosen, picked by its id."""
    return Look(PALETTE[(habit_id - 1) % len(PALETTE)], EMOJIS[(habit_id - 1) % len(EMOJIS)])


def look_of(storage: Storage, habit_id: int) -> Look:
    """A Habit's looks: what was chosen, with its default for anything not chosen."""
    colour, emoji = storage.chosen_look(habit_id)
    default = default_look(habit_id)
    return Look(colour or default.colour, emoji or default.emoji)


def suggested_emojis(name: str) -> list[str]:
    """Emojis that suit a Habit's name, best first; none when nothing in the name is recognised."""
    words = re.findall(r"\w+", name.casefold())
    found = []
    for stems, emoji in SUGGESTIONS:
        if emoji not in found and any(word.startswith(stem) for word in words for stem in stems):
            found.append(emoji)
    return found


def chosen_look(name: str, colour, emoji) -> tuple[str | None, str | None]:
    """The colour and emoji to keep for a new Habit, from what was picked (None if not picked).

    An unpicked emoji becomes the first that suits the name, if one does; an
    unpicked colour stays unpicked, so it defaults by id. A colour that isn't a
    #RRGGBB colour, or an emoji that is too long to be one, is refused.
    """
    colour = colour.strip() if isinstance(colour, str) and colour.strip() else None
    emoji = emoji.strip() if isinstance(emoji, str) and emoji.strip() else None
    if colour is not None and not _COLOUR.match(colour):
        raise HabitError("Pick a colour from the colour picker.")
    if emoji is not None and len(emoji) > 16:
        raise HabitError("Pick one emoji.")
    if emoji is None:
        emoji = next(iter(suggested_emojis(name)), None)
    return (colour.upper() if colour else None), emoji


def picker_choices(name: str = "") -> dict:
    """What the add sheet's pickers offer, with the emojis that suit `name` first."""
    return {
        "colours": [{"colour": colour, "name": label} for colour, label in zip(PALETTE, COLOUR_NAMES)],
        "emoji_groups": [{"label": label, "emojis": list(emojis)} for label, emojis in PICKER_EMOJIS],
        "suggested": suggested_emojis(name),
    }
