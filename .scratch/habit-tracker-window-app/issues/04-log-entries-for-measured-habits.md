# 04: Log Entries for measured Habits

**What to build:** Each due **Habit** with a **Unit** shows its progress and an amount box with an **Add** button (Enter works too). Adding records an **Entry** for today at the current time. The status line names what was recorded and the exact command to remove it, for example "Recorded 12 pages for Read. Undo in the terminal: habit unlog 7", and the box clears. An amount that isn't a number greater than zero is refused with the CLI's message in red. The row shows **Done** once the **Entries** reach the **Daily goal**, or after any **Entry** when there's no goal.

Spec: `.scratch/habit-tracker-window-app/spec.md` (stories 19-23, 37-39)

**Blocked by:** 02

**Status:** done

- [x] View model tests: logging 12 then 10 against a goal of 20 shows "22/20 pages" and **Done**
- [x] View model tests: the status message contains `habit unlog <id>` with the id of the **Entry** just recorded, and that id removes it via the CLI
- [x] View model tests: "abc", "0" and "-3" are refused with the CLI's wording and record nothing
- [x] View model tests: a measured **Habit** with no goal is **Done** after one **Entry**
- [x] The window draws the amount box and **Add** button for measured due rows, submits on Enter, and clears the box after success
- [x] All existing tests still pass

## Comments

Built test-first in 1f6ab96, merged in 2d36547. The status line reuses the CLI's log message plus " Undo in the terminal: habit unlog <id>" rather than the ticket's shorter example wording; a refused amount stays in the box. Renamed to `TodayView.record_entry` in the review fixes (8e8b80d). Integration branch `window-app`, 159 tests green.
