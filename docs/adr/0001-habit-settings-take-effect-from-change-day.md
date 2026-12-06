# Habit settings take effect from the day they change

A Habit's Schedule, Unit and Daily goal can change over time, and past Days must keep being judged by the settings that were in force on them, so changing "Floss" from Mon/Wed/Fri to daily doesn't wipe out a Streak earned under the old Schedule. We therefore keep each Habit's settings as a dated history rather than a single current value, and every "was it due / was it Done" question looks up the settings for that Day.

## Considered Options

- **Apply new settings to the whole history.** Simpler storage and logic, but a Schedule change could silently rewrite past Streaks. Rejected because the tracker exists to reward consistency, and that history should not move under you.
