"""How a Daily Report line's progress and Streak are worded, for every front end."""

from habit_tracker.domain import ReportLine


def progress_text(line: ReportLine) -> str:
    """The line's total against its Daily goal and its Weekly target progress, or ""."""
    parts = []
    if line.unit is not None and line.daily_goal is None:
        parts.append(f"{line.total:g} {line.unit}")
    elif line.unit is not None:
        parts.append(f"{line.total:g}/{line.daily_goal:g} {line.unit}")
    if line.weekly_target is not None:
        parts.append(f"{line.done_this_week}/{line.weekly_target} this week")
    return "  ".join(parts)


def streak_text(line: ReportLine) -> str:
    """The line's Streak, in weeks for a Weekly target, otherwise in days."""
    period = "week" if line.streak_in_weeks else "day"
    plural = "" if line.streak == 1 else "s"
    return f"streak {line.streak} {period}{plural}"
