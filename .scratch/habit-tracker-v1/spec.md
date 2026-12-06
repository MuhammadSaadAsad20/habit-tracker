# Spec: habit-tracker v1

Status: ready-for-agent

## Problem Statement

I want to build a few **Habits** (reading, flossing, going to the gym) but I lose track of whether I'm actually keeping them up. Some are daily, some only on certain days, some "3 times a week"; some are yes/no, some I measure (pages, km). Without a record I can't tell at the end of a **Day** what I've done, what's still due, or how long I've kept each one going, so there's nothing pushing me to keep at the ones I'm neglecting.

## Solution

A single-person command-line habit tracker. I define **Habits**, each with a **Schedule** (**Weekdays** or a **Weekly target**) and optionally a **Unit** and **Daily goal**. During the day I record a quick **Check-in** or a timestamped **Entry** with a quantity. Whenever I like, I ask for a **Daily Report** for today (or any past **Day**) showing every due **Habit**, whether it is **Done**, my quantity against the **Daily goal**, and my current **Streak**. **Habits** I keep missing stay on the report until I deal with them; I can **Archive** a **Habit** to set it aside without losing its history, or delete it for good. Data persists locally in SQLite.

## User Stories

### Defining Habits

1. As a user, I want to add a **Habit** by name, so that I can start tracking it.
2. As a user, I want a new **Habit** to be due every day unless I say otherwise, so that the common case needs no options.
3. As a user, I want to give a **Habit** a **Weekdays** **Schedule** such as Mon/Wed/Fri, so that it is only due on the days I intend to do it.
4. As a user, I want to give a **Habit** a **Weekly target** such as 3 times a week, so that I can do it on whichever days suit me.
5. As a user, I want to give a **Habit** a **Unit** such as pages or km, so that I can record how much I did.
6. As a user, I want to give a measured **Habit** an optional **Daily goal**, so that it only counts as **Done** once I hit the amount I'm aiming for.
7. As a user, I want **Habit** names to be unique ignoring case, so that "read" and "Read" never become two different **Habits**.
8. As a user, I want to be told clearly when I try to add a **Habit** whose name is already taken (including by an **Archived** one), so that I don't create duplicates.
9. As a user, I want to refer to a **Habit** by its name in any case, so that I don't have to remember exact capitalisation.
10. As a user, I want to list my **Habits** with their **Schedule**, **Unit** and **Daily goal**, so that I can see how everything is set up.
11. As a user, I want the list to show **Archived** **Habits** separately, so that I can find ones I've set aside.

### Changing Habits

12. As a user, I want to change a **Habit**'s **Schedule**, so that it fits how I actually live now.
13. As a user, I want to change or remove a **Habit**'s **Daily goal**, so that I can raise or lower the bar.
14. As a user, I want to add, change or remove a **Habit**'s **Unit**, so that I can start or stop measuring it.
15. As a user, I want such changes to apply only from the **Day** I make them, so that past **Days** and my existing **Streak** are still judged by the rules I was following at the time.
16. As a user, I want several changes on the same **Day** to leave only the last one in force for that **Day**, so that I can correct a change I just got wrong.
17. As a user, I want to rename a **Habit** and keep all its history and its **Streak**, so that I can tidy names without starting over.
18. As a user, I want a rename to be refused if the new name is already taken, so that names stay unique.

### Recording

19. As a user, I want to record a **Check-in** for a **Habit** today, so that I can quickly mark it as done.
20. As a user, I want a second **Check-in** on the same **Day** to change nothing and tell me it was already checked in, so that I can't double count.
21. As a user, I want to record an **Entry** with a quantity for a measured **Habit**, so that I can track how much I did.
22. As a user, I want an **Entry**'s time to default to now, so that recording in the moment is one short command.
23. As a user, I want to record several **Entries** for a **Habit** on one **Day**, so that I can log each session separately.
24. As a user, I want decimal quantities such as 3.5 km to be accepted, so that I can measure precisely.
25. As a user, I want zero or negative quantities to be refused, so that mistakes don't corrupt my totals.
26. As a user, I want an **Entry** on a **Habit** without a **Unit** to be refused with a hint to use a **Check-in** or add a **Unit**, so that I understand why.
27. As a user, I want to **Check-in** a measured **Habit** too, so that I can mark it **Done** on a day I didn't measure it.
28. As a user, I want to record a **Check-in** or **Entry** for a past **Day**, so that I can catch up when I forgot.
29. As a user, I want to give a time of day for a backfilled **Entry** but not be forced to, so that I can backfill even when I don't remember when.
30. As a user, I want recording for a future **Day** to be refused, so that I can't fake progress.
31. As a user, I want recording for a **Day** before the **Habit** was created to be refused, so that history starts when tracking started.
32. As a user, I want recording on a **Day** the **Habit** isn't due to be accepted, so that extra effort is never rejected.
33. As a user, I want recording on an **Archived** **Habit** to be refused with a hint to restore it, so that I don't add to something I set aside by mistake.
34. As a user, I want a **Day** to run from local midnight to midnight, so that an **Entry** at 00:30 belongs to the new **Day**.

### Fixing mistakes

35. As a user, I want to remove a **Check-in** for a **Day**, so that I can undo checking in the wrong **Habit**.
36. As a user, I want to see a **Habit**'s **Entries** for a **Day** with something I can refer to each one by, so that I can pick the one to remove.
37. As a user, I want to remove a single **Entry**, so that a typo like 120 instead of 12 doesn't stick.
38. As a user, I want the **Daily Report** and **Streak** to reflect removals immediately, so that the numbers are always honest.

### Daily Report

39. As a user, I want a **Daily Report** for today with one command, so that I can see where I stand at the end of the day.
40. As a user, I want a **Daily Report** for any past **Day**, so that I can look back at how a specific day went.
41. As a user, I want the report to list each **Habit** due that **Day** and whether it is **Done**, so that I know what's left.
42. As a user, I want measured **Habits** in the report to show the **Day**'s total against the **Daily goal** in the **Unit**, so that I know how far I have to go.
43. As a user, I want each **Habit** in the report to show its **Streak** in **Days** or **Weeks** as appropriate, so that I feel the cost of breaking it.
44. As a user, I want **Habits** not due that **Day** listed apart, so that they don't clutter what I need to do but I can still see any extra work recorded.
45. As a user, I want a **Weekly target** **Habit** to show as due each **Day** until that **Week**'s target is met, with progress like "2/3 this week", so that it keeps nudging me until I've done enough.
46. As a user, I want a **Weekly target** **Habit** to move to "not due" once its target is met for the **Week**, so that it gets out of my way.
47. As a user, I want **Habits** I keep missing to stay on the report whenever they're due, so that I keep feeling the push to do them.
48. As a user, I want **Archived** **Habits** left out of the report, so that I only see what I'm actively working on.
49. As a user, I want a clear message when I have no **Habits** yet, so that I know what to do first.

### Streaks

50. As a user, I want a **Weekdays** **Habit**'s **Streak** to count consecutive due **Days** that were **Done**, so that it reflects my consistency.
51. As a user, I want **Days** a **Habit** isn't due to neither extend nor break its **Streak**, so that Mon/Wed/Fri **Habits** aren't punished on Tuesdays.
52. As a user, I want today not to break my **Streak** before today is over, so that the morning report doesn't show 0 for something I'll do tonight.
53. As a user, I want a **Weekly target** **Habit**'s **Streak** to count consecutive **Weeks** whose target was met, so that it matches how I think about it.
54. As a user, I want the current **Week** not to break a **Weekly target** **Streak** before the **Week** ends, so that Monday doesn't reset me.
55. As a user, I want past **Days** to be judged by the **Schedule** and **Daily goal** in force on them, so that changing settings doesn't rewrite my history.

### Archive and delete

56. As a user, I want to **Archive** a **Habit**, so that I can set it aside without losing its history.
57. As a user, I want to restore an **Archived** **Habit**, so that I can pick it back up.
58. As a user, I want **Days** while a **Habit** was **Archived** to be not due, so that its **Streak** resumes where it left off on restore.
59. As a user, I want a **Week** in which a **Weekly target** **Habit** was **Archived** on any **Day** to extend the **Streak** if its target was met and otherwise leave it unchanged, so that archiving mid-week behaves like a pause.
60. As a user, I want to delete a **Habit** permanently along with all its **Check-ins** and **Entries**, so that I can clear out something I'm finished with.
61. As a user, I want deleting to require me to type the **Habit**'s name to confirm, so that I can't wipe history by accident.
62. As a user, I want a delete to be abandoned if the confirmation doesn't match, so that a typo is safe.

### Storage and general

63. As a user, I want my data stored in a single local SQLite file in my home directory, so that it persists between runs with no setup.
64. As a user, I want to point the tracker at a different data file with an environment variable, so that I can keep separate data or test safely.
65. As a user, I want clear one-line error messages and a non-zero exit code on failure, so that I can tell when something didn't work.
66. As a user, I want built-in help for every command, so that I don't need to remember options.

## Implementation Decisions

- **Shape**: three modules behind the existing `habit` console entry point.
  - A **CLI** module that parses arguments (standard-library `argparse`), calls the domain, prints results, and returns an exit code.
  - A **domain** module holding the rules: what's due on a **Day**, whether a **Habit** is **Done**, **Streak** calculation, **Daily Report** assembly, and validation (names, quantities, past/future/creation-day limits, archived state).
  - A **storage** module wrapping `sqlite3`: opening/creating the database, schema creation, and reading/writing **Habits**, settings history, archive periods, **Check-ins** and **Entries**.
- **Entry point contract**: `main(argv=None, *, now=None, db_path=None) -> int`. `argv` defaults to the process arguments, `now` to the current local time, `db_path` to the `HABIT_TRACKER_DB` environment variable or else `~/.habit-tracker.db`. Returns 0 on success, non-zero on any user error. Output goes to stdout, errors to stderr. Injecting `now` is how "today" is controlled; nothing else reads the clock.
- **Commands** (names may be refined during implementation, but the set is fixed):
  - `add NAME [--days mon,wed,fri | --weekly N] [--unit UNIT] [--goal QTY]`
  - `edit NAME [--days ... | --weekly N | --daily] [--unit UNIT | --no-unit] [--goal QTY | --no-goal] [--rename NEW]`
  - `list` (active **Habits**, then **Archived** ones)
  - `checkin NAME [--day YYYY-MM-DD]` and `uncheck NAME [--day YYYY-MM-DD]`
  - `log NAME QTY [--day YYYY-MM-DD] [--time HH:MM]` records an **Entry**
  - `entries NAME [--day YYYY-MM-DD]` lists a **Day**'s **Entries** with an id; `unlog ENTRY_ID` removes one
  - `report [--day YYYY-MM-DD]`
  - `archive NAME`, `restore NAME`
  - `delete NAME` prompts on stdin for the name and only deletes on an exact (case-insensitive) match
- **Settings history (ADR 0001)**: a **Habit**'s **Schedule**, **Unit** and **Daily goal** are stored as dated rows, each effective from a **Day**. The settings for any **Day** are the latest row effective on or before it. The first row's **Day** is the **Habit**'s creation **Day**. A second change on the same **Day** replaces that **Day**'s row. Rename is not part of this history: the name is a single current value.
- **Archive history**: archiving and restoring are stored as dated periods, so "was it **Archived** on **Day** X" can be answered for any past **Day**. A **Habit** is archived from the **Day** it is archived through the **Day** before it is restored.
- **Schema** (tables, conceptually): habits (id, name, name stored case-folded for uniqueness, created day); habit settings (habit, effective-from day, schedule kind, weekdays set, weekly target, unit, daily goal); archive periods (habit, from day, to day or open); check-ins (habit, day; unique per habit+day); entries (id, habit, day, optional time, quantity). Deleting a **Habit** cascades to all of these.
- **Due rules**:
  - **Weekdays**: due on a **Day** when that weekday is in the set in force that **Day**, the **Habit** existed, and it wasn't **Archived**.
  - **Weekly target**: due on a **Day** when fewer than N **Days** earlier in the same **Week** were **Done** (so a **Habit** that meets its target today still shows today as due and **Done**), subject to the same existence/archive conditions.
- **Done**: as in the glossary. Entries are summed per **Day**; a **Check-in** always makes it **Done**. The **Daily goal** and **Unit** used are those in force that **Day**.
- **Streak rules**:
  - **Weekdays**: walk back from the report **Day**. The report **Day** itself adds 1 if **Done** and is skipped otherwise. Each earlier due **Day** adds 1 if **Done** and ends the walk if not. Non-due and **Archived** **Days** are skipped. The walk ends at the creation **Day**.
  - **Weekly target**: walk back by **Week** from the report **Day**'s **Week**. The current **Week** adds 1 if met, otherwise is skipped. An earlier **Week** adds 1 if met; if not met, it is skipped when it contains any **Archived** **Day** or any **Day** before creation, and otherwise ends the walk. A **Week**'s target is the one in force on its last **Day** (or on the report **Day** for the current **Week**).
  - A **Streak** is reported "as of" the report **Day**, so a past **Daily Report** shows the **Streak** as it stood then.
- **Daily Report output**: a heading with the **Day**; a "Due" section with one line per due **Habit** showing a done marker, name, quantity vs **Daily goal** with **Unit** (measured **Habits**), "k/N this week" (**Weekly target** **Habits**) and the **Streak** with its unit (days/weeks); then a "Not due" section listing remaining active **Habits**, including anything recorded on them that **Day**. Exact formatting is left to implementation.

## Testing Decisions

- **One seam: the CLI entry point.** Tests call `main([...], now=..., db_path=tmp_path / "habits.db")` and assert on stdout, stderr and the return code. No test imports the domain or storage modules directly, so internals can be refactored freely.
- **Good tests** describe user-visible behaviour in glossary terms ("streak survives a non-due day", "entry before creation day is refused") and set up state through the same commands a user would run, never by writing to the database directly.
- A small test helper that runs a command string with a given `now` and returns the output keeps tests readable.
- Time is controlled only through `now`; tests should cover **Week** boundaries (Sunday → Monday), local midnight, and settings changes mid-**Week**.
- `delete` confirmation is tested by supplying stdin.
- **Prior art**: the existing smoke test calls `main()` and asserts on captured output. It will need updating once `main` stops printing the placeholder.
- Build test-first, one behaviour at a time, keeping `python -m pytest` green (per CLAUDE.md).

## Out of Scope

- Quit (break-a-bad-habit) **Habits**; phrase them as build **Habits** like "Smoke-free day".
- Any report other than the **Daily Report**: weekly/monthly reports, charts, history browsing, export.
- Reminders or notifications of any kind.
- Multiple users, profiles, sync, or any network access.
- Schedules beyond **Weekdays** and **Weekly target** (e.g. monthly, every N days).
- Non-standard-library dependencies.

## Further Notes

- Glossary: `GLOSSARY.md`. Decision record: `docs/adr/0001-habit-settings-take-effect-from-change-day.md`.
- Two rules above were derived rather than discussed, and should be confirmed or changed during implementation:
  - A **Week** partly before the **Habit**'s creation **Day** is treated like a partly **Archived** **Week** (extends the **Streak** if met, otherwise skipped).
  - A **Weekly target** **Week** is judged by the target in force on its last **Day**.
- **Open question**: when a **Habit** switches **Schedule** kind (**Weekdays** ↔ **Weekly target**), its **Streak** changes unit. Proposed default: the **Streak** counts only from the change **Day** onward. Confirm before implementing that case; until then it may be left as a ticket of its own.
- This spec is large for a practice repo; `/to-tickets` should slice it into thin, end-to-end tickets (e.g. add + checkin + report for daily **Habits** first), each built test-first.
