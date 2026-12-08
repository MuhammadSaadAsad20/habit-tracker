"""How a Habit's Schedule is chosen, read from day names and described, for every front end."""

from enum import Enum

DAY_NAMES = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


class ScheduleChoice(Enum):
    """The three kinds of Schedule a new Habit can have."""

    EVERY_DAY = "Every day"
    ON_THESE_WEEKDAYS = "On these weekdays"
    WEEKLY_TARGET = "N days a week"

    @classmethod
    def of(cls, settings) -> "ScheduleChoice":
        """The choice that gives a Habit's settings their Schedule."""
        if settings.is_weekly:
            return cls.WEEKLY_TARGET
        return cls.EVERY_DAY if settings.is_daily else cls.ON_THESE_WEEKDAYS


def chosen_schedule(
    choice: ScheduleChoice, weekdays: set[int], weekly_target: int | None
) -> tuple[set[int] | None, int | None]:
    """The Weekdays and Weekly target to give Tracker.add_habit for a choice, dropping the other's."""
    if choice is ScheduleChoice.ON_THESE_WEEKDAYS:
        return set(weekdays), None
    if choice is ScheduleChoice.WEEKLY_TARGET:
        return None, weekly_target
    return None, None


def edited_schedule(
    choice: ScheduleChoice, weekdays: set[int], weekly_target: int | None
) -> tuple[set[int] | None, int | None]:
    """As chosen_schedule, for Tracker.edit: Every day names all seven Weekdays, since edit reads None as "keep"."""
    if choice is ScheduleChoice.EVERY_DAY:
        return set(range(7)), None
    return chosen_schedule(choice, weekdays, weekly_target)


def parse_weekdays(text: str) -> set[int]:
    """Comma-separated day names (any case, three letters or more) as 0 (Mon) to 6 (Sun)."""
    days = set()
    for part in text.split(","):
        name = part.strip().lower()[:3]
        if name not in DAY_NAMES:
            raise ValueError(f"{part!r} is not a day of the week")
        days.add(DAY_NAMES.index(name))
    return days


def describe(settings) -> str:
    """A Habit's settings in one line: its Schedule, then its Unit and Daily goal if any."""
    if settings.is_weekly:
        text = f"Weekly target {settings.weekly_target}"
    elif settings.is_daily:
        text = "daily"
    else:
        text = ", ".join(DAY_NAMES[int(d)].title() for d in settings.weekdays)
    if settings.unit is not None:
        text += f"  in {settings.unit}"
    if settings.daily_goal is not None:
        text += f", Daily goal {settings.daily_goal:g}"
    return text
