# 04: Measured Habits: Unit, Daily goal and Entries

**What to build:** I can give a **Habit** a **Unit** and an optional **Daily goal**, then record timestamped **Entries** with quantities. A measured **Habit** is **Done** when its **Entries** reach the **Daily goal** (or on any **Entry** if there's no goal, or on a **Check-in**), and the **Daily Report** shows the **Day**'s total against the goal.

**Blocked by:** 03

**Status:** done

- [x] `add NAME --unit UNIT [--goal QTY]` creates a measured **Habit**; `--goal` without `--unit` is refused
- [x] `log NAME QTY` records an **Entry** at the time of `now`
- [x] Several **Entries** on one **Day** are summed
- [x] Decimal quantities are accepted; zero and negative quantities are refused
- [x] `log` on a **Habit** without a **Unit** is refused with a hint to `checkin` or add a **Unit**
- [x] `log NAME QTY --day YYYY-MM-DD [--time HH:MM]` backfills with the same **Day** limits as ticket 03; the time is optional
- [x] **Done** follows the glossary: **Check-in**, or total reaches the **Daily goal**, or any **Entry** when there's no goal
- [x] `report` shows a measured **Habit**'s total and **Daily goal** in its **Unit** (e.g. "12/20 pages")
- [x] **Streak** uses the measured **Done** rule

## Comments

Implemented test-first through `main()` only (36 tests green). Three tests passed on first run because the behaviour already existed: a **Check-in** making a measured **Habit** **Done** (it is checked first), **Entries** sharing the **Day** limits of **Check-ins** (one shared check), and the measured **Streak** (the **Streak** uses the same **Done** rule). `--time` without `--day` records today at that time.

The settings table gained `unit` and `daily_goal` columns. There is no migration, so a database created before this ticket would need recreating; none existed outside throwaway test databases.
