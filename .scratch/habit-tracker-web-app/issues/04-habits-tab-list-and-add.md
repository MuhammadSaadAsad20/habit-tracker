# 04: Habits tab: see and add Habits

**What to build:** The Habits tab lists every **Habit** as a colourful row with its emoji, name and a description of its **Schedule**, **Unit** and **Daily goal** worded as `habit list` words them, with **Archived** **Habits** in their own section. An "Add habit" button (also used by Today's empty state) opens a sheet with name, emoji picker, colour picker, **Schedule** (*Every day*, *On these weekdays* with seven day chips, *N days a week* with a 1-7 stepper), optional **Unit** and optional **Daily goal** (enabled only with a **Unit**). Colour and emoji are stored in a new `habit_looks` table; left unpicked they default as in ticket 01. Invalid input is refused with the domain's message shown in the sheet.

Spec: `.scratch/habit-tracker-web-app/spec.md` (stories 14, 19, 20, 24, 25)

**Blocked by:** 01

**Status:** done

- [x] `habit_looks` is created with `CREATE TABLE IF NOT EXISTS` and cascades on delete; an existing database upgrades in place; the CLI's output is unchanged
- [x] API tests: each **Schedule** choice adds a **Habit** whose description matches what `habit list` shows; chosen colour and emoji are kept and shown in the report; unpicked ones default
- [x] API tests: blank name, duplicate name, no weekdays, target 0 or 8, goal 0 are each refused with the domain's message and add nothing
- [x] API test: **Archived** **Habits** are listed apart
- [x] The list and add sheet work, checked by hand at phone size, with a screenshot in the comments
- [x] All existing tests still pass

## Comments

Built test-first in c6b3471 and 9490909, merged in 5c54f57. `habit_looks` table; unpicked emoji suits the name where it can. Hand check: `screenshots/04-habits.png`, `04-habits-sheet.png`. Code review fixes merged in c07c75e. Integration branch `web-app`, 268 tests green.
