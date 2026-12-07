"""A Habit's looks in the web app: a gem colour and a Lucide icon. Presentation only, not domain.

Every Habit has looks. A gem, icon or emoji chosen in the app's pickers is kept in
the `habit_looks` table; whatever isn't chosen is automatic: `automatic_look` picks
an icon and gem from keywords in the Habit's current name ("Read" gets a book,
"Run" footprints), falling back to its id. That one function serves Habits added in
the app, edited in it and made with the CLI, so they all agree.

A gem is one of the 8 named `GEMS`, stored as its hex; a colour chosen before gems
(any #RRGGBB) still shows, with no gem name. Icons are names from the bundled Lucide
set (`HABIT_ICONS`). An emoji chosen before icons still comes through as `emoji`;
otherwise `emoji` is the one standing in for the icon, for screens still drawing emoji.

The add sheet's picks are read by `picked_look`; the edit sheet's by `edited_look`
and kept with `restyle`. Either way a pick sent as null ("Auto") goes back to automatic.
"""

import re
from typing import NamedTuple

from habit_tracker.domain import HabitError
from habit_tracker.schedule import ScheduleChoice
from habit_tracker.storage import ChosenLook, Storage

GEMS = (
    ("Ruby", "#FF5A7A"),
    ("Amber", "#FFB547"),
    ("Emerald", "#34D399"),
    ("Sapphire", "#60A5FA"),
    ("Amethyst", "#A78BFA"),
    ("Topaz", "#FACC15"),
    ("Aquamarine", "#2DD4BF"),
    ("Rose quartz", "#F9A8D4"),
)
_GEM_COLOUR = dict(GEMS)
_GEM_NAME = {colour: name for name, colour in GEMS}

# The icons a Habit can have (Lucide names), in picker order, each with a label and the
# emoji standing in for it on screens that still draw emoji.
HABIT_ICONS = (
    ("book-open", "Book", "📚"),
    ("footprints", "Footprints", "🏃"),
    ("person-cycling", "Cycling", "🚴"),
    ("dumbbell", "Dumbbell", "💪"),
    ("droplet", "Droplet", "💧"),
    ("apple", "Apple", "🍎"),
    ("coffee", "Cup", "🍵"),
    ("bed", "Bed", "😴"),
    ("moon", "Moon", "🌙"),
    ("sun", "Sun", "🌞"),
    ("sunrise", "Sunrise", "⏰"),
    ("leaf", "Leaf", "🌱"),
    ("heart", "Heart", "❤️"),
    ("brain", "Brain", "🧠"),
    ("pen-line", "Pen", "✍️"),
    ("eighth-notes", "Music", "🎵"),
    ("palette", "Palette", "🎨"),
    ("code", "Code", "💻"),
    ("face-slightly-smiling", "Smile", "😊"),
    ("sparkles", "Sparkles", "✨"),
    ("star", "Star", "⭐"),
    ("flame", "Flame", "🔥"),
    ("target", "Target", "🎯"),
    ("trophy", "Trophy", "🏆"),
    ("award", "Award", "🏅"),
    ("trending-up", "Trending up", "💰"),
    ("timer", "Timer", "⏱️"),
    ("bell", "Bell", "🔔"),
    ("calendar", "Calendar", "📅"),
    ("repeat", "Repeat", "🔁"),
    ("list-checks", "Checklist", "✅"),
)
_ICON_EMOJI = {name: emoji for name, _, emoji in HABIT_ICONS}

# Name words (matched at the start of a word, ignoring case), with the icon and gem that
# suit them. The first rule a name matches wins, so activities come before times of day.
KEYWORD_LOOKS = (
    (("read", "book", "page", "chapter", "novel"), "book-open", "Sapphire"),
    (("run", "jog", "walk", "step", "hike"), "footprints", "Amber"),
    (("cycl", "bike", "ride", "spin"), "person-cycling", "Topaz"),
    (("gym", "lift", "push", "pull", "workout", "exercis", "train", "plank", "squat", "press"),
     "dumbbell", "Ruby"),
    (("water", "drink", "hydrat", "swim"), "droplet", "Aquamarine"),
    (("fruit", "eat", "veg", "apple", "salad", "meal", "cook", "diet"), "apple", "Emerald"),
    (("tea", "coffee"), "coffee", "Amber"),
    (("sleep", "bed", "nap"), "bed", "Amethyst"),
    (("medit", "yoga", "breath", "calm", "mindful", "plant", "garden"), "leaf", "Emerald"),
    (("stretch", "pray", "grat", "thank", "vitamin", "pill", "medic", "tablet"), "heart", "Rose quartz"),
    (("study", "learn", "course", "lesson", "homework", "language", "duolingo"), "brain", "Sapphire"),
    (("writ", "journal", "diary", "blog"), "pen-line", "Amethyst"),
    (("music", "sing", "song", "piano", "guitar", "practis", "practic"), "eighth-notes", "Amethyst"),
    (("draw", "paint", "sketch", "art"), "palette", "Rose quartz"),
    (("code", "coding", "program"), "code", "Sapphire"),
    (("floss", "teeth", "tooth", "brush", "clean", "tidy"), "sparkles", "Aquamarine"),
    (("smile", "happy", "mood", "laugh"), "face-slightly-smiling", "Topaz"),
    (("save", "saving", "budget", "money", "invest"), "trending-up", "Emerald"),
    (("plan", "goal", "focus"), "target", "Ruby"),
    (("wake", "morning", "early"), "sunrise", "Topaz"),
    (("night", "evening"), "moon", "Amethyst"),
)

# Icons for names no keyword suits, picked by id (gems likewise, in GEMS order).
FALLBACK_ICONS = ("sparkles", "star", "target", "flame", "leaf", "heart", "sun", "award")

# What the emoji picker offers, in labelled groups (for screens still drawing emoji).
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

# The Schedule picker's segments, in order, with an icon each.
SCHEDULE_ICONS = {
    ScheduleChoice.EVERY_DAY: "🌞",
    ScheduleChoice.ON_THESE_WEEKDAYS: "📅",
    ScheduleChoice.WEEKLY_TARGET: "🎯",
}

_COLOUR = re.compile(r"^#[0-9A-Fa-f]{6}$")


class Look(NamedTuple):
    colour: str
    gem: str | None  # The gem's name; None for a colour chosen before gems.
    icon: str
    emoji: str


def automatic_look(name: str, habit_id: int) -> tuple[str, str]:
    """The icon and gem colour a Habit has until they're chosen: from keywords in its name,
    else picked by its id."""
    rule = _keyword_rule(name)
    if rule:
        return rule[1], _GEM_COLOUR[rule[2]]
    return FALLBACK_ICONS[(habit_id - 1) % len(FALLBACK_ICONS)], GEMS[(habit_id - 1) % len(GEMS)][1]


def look_of(storage: Storage, habit_id: int, name: str) -> Look:
    """A Habit's looks: what was chosen, automatic for anything not chosen."""
    chosen = storage.chosen_look(habit_id)
    auto_icon, auto_colour = automatic_look(name, habit_id)
    colour = chosen.colour or auto_colour
    icon = chosen.icon or auto_icon
    return Look(colour, _GEM_NAME.get(colour), icon, chosen.emoji or _ICON_EMOJI.get(icon, "✨"))


def suggested_emojis(name: str) -> list[str]:
    """Emojis that suit a Habit's name, best first; none when nothing in the name is recognised."""
    words = _words(name)
    found = []
    for stems, emoji in SUGGESTIONS:
        if emoji not in found and any(word.startswith(stem) for word in words for stem in stems):
            found.append(emoji)
    return found


def picked_look(sent: dict) -> ChosenLook:
    """The looks to keep for a new Habit, from what the add sheet picked (None: automatic).

    A colour that isn't a #RRGGBB colour, an emoji too long to be one or an icon the
    picker doesn't offer is refused."""
    return ChosenLook(_picked_colour(sent.get("colour")), _picked_emoji(sent.get("emoji")),
                      _picked_icon(sent.get("icon")))


def edited_look(chosen: ChosenLook, sent: dict) -> ChosenLook:
    """The looks to keep after an edit sheet sent `sent`: a pick left out stays as `chosen`;
    one sent as null (the "Auto" choice) goes back to automatic, as on the add sheet."""
    return ChosenLook(
        _picked_colour(sent["colour"]) if "colour" in sent else chosen.colour,
        _picked_emoji(sent["emoji"]) if "emoji" in sent else chosen.emoji,
        _picked_icon(sent["icon"]) if "icon" in sent else chosen.icon,
    )


def restyle(storage: Storage, habit_id: int, look: ChosenLook) -> bool:
    """Keep a Habit's newly chosen look; True if it differs from what was chosen before."""
    if look == storage.chosen_look(habit_id):
        return False
    storage.set_look(habit_id, look)
    return True


def picker_choices(name: str = "") -> dict:
    """What the add and edit sheets' pickers offer, with what suits `name`.

    Each Schedule says which of its details the sheet shows: the weekday chips or the
    Weekly target stepper, so the page needn't know the choices itself. `colours` is
    `gems` again, in the shape the emoji-era sheet reads.
    """
    rule = _keyword_rule(name)
    return {
        "schedules": [
            {
                "value": choice.name,
                "label": choice.value,
                "icon": icon,
                "shows_weekdays": choice is ScheduleChoice.ON_THESE_WEEKDAYS,
                "shows_weekly_target": choice is ScheduleChoice.WEEKLY_TARGET,
            }
            for choice, icon in SCHEDULE_ICONS.items()
        ],
        "gems": [{"name": gem, "colour": colour} for gem, colour in GEMS],
        "colours": [{"colour": colour, "name": gem} for gem, colour in GEMS],
        "icons": [{"name": icon, "label": label} for icon, label, _ in HABIT_ICONS],
        "suggested_icon": rule[1] if rule else None,
        "suggested_gem": _GEM_COLOUR[rule[2]] if rule else None,
        "emoji_groups": [{"label": label, "emojis": list(emojis)} for label, emojis in PICKER_EMOJIS],
        "suggested": suggested_emojis(name),
    }


def _words(name: str) -> list[str]:
    return re.findall(r"\w+", name.casefold())


def _keyword_rule(name: str):
    """The first KEYWORD_LOOKS rule a word of the name starts with, or None."""
    words = _words(name)
    return next((rule for rule in KEYWORD_LOOKS
                 if any(word.startswith(stem) for word in words for stem in rule[0])), None)


def _picked_colour(colour) -> str | None:
    colour = colour.strip() if isinstance(colour, str) and colour.strip() else None
    if colour is not None and not _COLOUR.match(colour):
        raise HabitError("Pick a colour from the colour picker.")
    return colour.upper() if colour else None


def _picked_emoji(emoji) -> str | None:
    emoji = emoji.strip() if isinstance(emoji, str) and emoji.strip() else None
    if emoji is not None and len(emoji) > 16:
        raise HabitError("Pick one emoji.")
    return emoji


def _picked_icon(icon) -> str | None:
    if icon is None or icon == "":
        return None
    if not isinstance(icon, str) or icon not in _ICON_EMOJI:
        raise HabitError("Pick an icon from the icon picker.")
    return icon
