# 02: A window showing today's Daily Report

**What to build:** Running `habit-app` (or `python -m habit_tracker.app`) opens a desktop window, with no console window behind it on Windows, showing today's **Daily Report** from the same database as the CLI. It has a heading naming today (for example "Today: Sunday 6 Dec 2026"), a **Due** section where each row shows whether the **Habit** is **Done**, its progress and its **Streak**, and a greyed **Not due** section. With no **Habits** it says "No habits yet". **Archived** **Habits** are left out and a **Weekly target** already met this **Week** is under **Not due**, exactly as in the CLI. A status line sits at the bottom. The window reloads whenever it regains focus, so changes made with the CLI and the move to a new **Day** after midnight appear. This ticket is read-only: no recording or adding yet.

The behaviour lives in a view model with no Tkinter in it, built from a database path and a clock; a thin `ttk` layer draws it.

Spec: `.scratch/habit-tracker-window-app/spec.md` (stories 1-15, 33-36)

**Blocked by:** 01

**Status:** done

- [x] `habit-app` is declared as a GUI script and `python -m habit_tracker.app` opens the window
- [x] The app uses the same database location as the CLI, honouring `HABIT_TRACKER_DB`
- [x] View model tests (fixed clock, temporary database) cover: heading text, Due and Not due rows, **Done** state, progress and **Streak** text matching the CLI's, the empty state, **Archived** **Habits** hidden, a met **Weekly target** under **Not due**
- [x] A view model test shows a **Check-in** made through the CLI appears after `refresh()`
- [x] A view model test shows moving the clock past midnight changes the heading and report on `refresh()`
- [x] The window refreshes on focus-in; it is resizable with a sensible minimum size
- [x] A smoke test builds the real window hidden against a temporary database, draws once and destroys it, skipping when no display is available
- [x] All existing tests still pass

## Comments

Built test-first in 7206c27 and 93f2a48, merged in 6947afa. `TodayView` (view_model.py) and `HabitWindow` (app.py). Done shows as `[x]`/`[ ]`; minimum size 420x280. Review fixes (8e8b80d): focus-in refreshes only when the window itself regains focus, and the add form reopens when the list becomes empty. Integration branch `window-app`, 159 tests green.
