# 01: Add a daily Habit, Check-in, and see it in the Daily Report

**What to build:** The first end-to-end path. I can add a **Habit** by name (due every **Day** by default), record a **Check-in** for it today, and run a **Daily Report** that lists today's due **Habits** and whether each is **Done**. Data persists in a local SQLite file between runs. This ticket also lays the ground every later ticket builds on: the `main(argv, *, now, db_path)` entry point returning an exit code, the storage module with the schema from the spec (including the dated settings history per ADR 0001, even though only one settings row exists yet), and a test helper that runs a command string at a given `now` against a temp database.

**Blocked by:** None (can start immediately)

**Status:** done

- [x] `main` accepts `argv`, `now` and `db_path`; `db_path` falls back to `HABIT_TRACKER_DB`, then `~/.habit-tracker.db`; it returns 0 on success and non-zero on a user error, with errors on stderr
- [x] `add NAME` creates a **Habit** due on all seven **Weekdays**, created on the **Day** of `now`
- [x] Adding a name already taken, in any case, is refused with a clear message
- [x] **Habits** are found by name ignoring case
- [x] `checkin NAME` records a **Check-in** for today; a second **Check-in** the same **Day** changes nothing and says it was already checked in
- [x] `checkin` on an unknown **Habit** is refused
- [x] `report` shows today's **Day** and each due **Habit** with a **Done** marker
- [x] `report` with no **Habits** says so and hints at `add`
- [x] Every command has `--help`
- [x] Data survives across separate `main` calls with the same `db_path`
- [x] The existing smoke test is updated to the new behaviour; `python -m pytest` is green

## Comments

Implemented test-first through `main()` only (11 tests green). The created **Day** is stored but not yet observable through the CLI; ticket 03 (refusing records before creation) is where it gets a test.
