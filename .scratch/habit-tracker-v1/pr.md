# habit-tracker v1: Habits, Check-ins, Entries, Streaks and the Daily Report

Range: `68fb322..b1ab8f7` (tickets 01–10 plus both rounds of code-review fixes)

## Summary

A single-person CLI for recording **Habits** and seeing how consistently you keep them, built test-first from `.scratch/habit-tracker-v1/spec.md`.

```diff
 src/habit_tracker/
-└── cli.py        # printed a placeholder
+├── cli.py        # argparse commands, report and list formatting
+├── domain.py     # the rules: due, Done, Streak, validation
+└── storage.py    # SQLite: Habits, dated settings, archive periods, Check-ins, Entries
```

Commands: `add`, `edit`, `list`, `archive`, `restore`, `delete`, `checkin`, `uncheck`, `log`, `entries`, `unlog`, `report`.

How `report` decides each line:

```text
daily_report(day)
  for each Habit that existed and wasn't Archived on day
    settings = settings in force on day        # ADR 0001: dated history
    due  = Weekdays: day's weekday in the set
           Weekly target: fewer than N Done Days earlier this Week
    Done = Check-in, or Entries reach the Daily goal, or any Entry with no goal
    Streak
      Weekdays:      consecutive due Days Done; non-due and Archived Days skipped
      Weekly target: consecutive Weeks met; partial Weeks skipped unless met
      today / this Week can extend but never break it
      a switch between Schedule kinds restarts the count
```

## Evidence

- **Before:** `habit report` (any command) → `habit-tracker: nothing here yet`; 1 smoke test.
  **After:**

  ```text
  $ habit log Read 12
  Recorded an Entry of 12 pages for Read on 2026-12-06.
  $ habit report
  Daily Report for 2026-12-06
  Due
    [ ] Read  12/20 pages  streak 0 days
    [x] Gym  1/3 this week  streak 0 weeks
  Not due
    Floss
  ```

- **Tests:** `python -m pytest` → 85 passed, all through the CLI's `main()` with a temporary database and a fixed `now`. Examples:

  ```text
  streak survives a non-due day          Mon/Wed/Fri, Done Mon Wed Fri Mon → streak 4 days
  partly Archived Week is skipped        met, missed+Archived, met → streak 2 weeks (was 1)
  switch Weekly target → Weekdays        2 met Weeks, then daily ×2 → streak 2 days (was 6)
  log Read nan                           refused, exit 1 (crashed before the review fixes)
  ```

## Merge Danger

**Door:** two-way for the code, one-way for the data

Code can be reverted freely. The SQLite schema has no migrations: a database written by this version is the format every later change must read, and the schema changed three times during v1 with older files needing to be recreated.

**Blast Radius:** local

One person, one machine, one file at `~/.habit-tracker.db` (or `HABIT_TRACKER_DB`). Nothing else consumes it. `delete` is the only destructive command and requires typing the Habit's name.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
