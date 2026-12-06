# 03: Tick and untick unmeasured Habits

**What to build:** Each due **Habit** without a **Unit** has a checkbox. Ticking it records a **Check-in** for today; unticking removes today's **Check-in**. The status line shows the same message the CLI prints (for example "Checked in Meditate on 2026-12-06."), errors in red, and the report reloads so **Done** and the **Streak** update. Measured **Habits** have no checkbox.

Spec: `.scratch/habit-tracker-window-app/spec.md` (stories 16-18, 37-39)

**Blocked by:** 02

**Status:** done

- [x] View model tests: checking in makes the row **Done** and extends its **Streak**; unchecking reverses it; the status message matches the CLI's wording
- [x] View model tests: a measured row offers no checkbox; an error from the domain shows as an error status, not an exception
- [x] The window draws a checkbox only for unmeasured due rows and wires it to the view model
- [x] All existing tests still pass

## Comments

Built test-first in fa9cef1, merged in 6ec3ae5. `TodayView.check_in` / `uncheck`; the checkbox is drawn only for unmeasured due rows. Integration branch `window-app`, 159 tests green.
