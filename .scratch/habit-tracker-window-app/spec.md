# Spec: habit-tracker window app v1

Status: ready-for-agent

## Problem Statement

I keep my **Habits** with the `habit` command, but typing commands to tick things off each day is a chore, and I can't see my **Daily Report** without asking for it. I want a window I can open, glance at, and click to record what I've done today, without remembering command names or options.

## Solution

A desktop window, opened with `habit-app`, that shows today's **Daily Report** laid out like the CLI's. Unmeasured **Habits** have a checkbox: ticking it records a **Check-in**, unticking removes it. Measured **Habits** (those with a **Unit**) show their progress and an amount box with an **Add** button that records an **Entry**. A folding form adds a new **Habit**. The window reads and writes the same database as the CLI, so both always agree, and it reloads whenever I act or click back into it. Anything beyond the daily routine (editing, **Archiving**, deleting, past **Days**, fixing **Entries**) stays in the CLI.

## User Stories

### Opening the app

1. As a user, I want to open the app with a `habit-app` command, so that I can start it the same way I start `habit`.
2. As a user, I want `python -m habit_tracker.app` to open it too, so that I can use it even when Python's Scripts folder isn't on my PATH.
3. As a Windows user, I want no console window to appear behind the app, so that it feels like a normal desktop program.
4. As a user, I want the app to use the same database as the CLI, including honouring `HABIT_TRACKER_DB`, so that my **Habits** are the same in both.
5. As a user, I want the window to be resizable with a sensible minimum size, so that nothing is cut off.

### Seeing today

6. As a user, I want a heading naming today, such as "Today: Sunday 6 Dec 2026", so that I know which **Day** I'm looking at.
7. As a user, I want a **Due** section listing each **Habit** due today, so that I see what I still need to do.
8. As a user, I want each due **Habit** to show whether it is **Done**, so that I can tell at a glance what's finished.
9. As a user, I want each due **Habit** to show its **Streak** in days, or in weeks for a **Weekly target**, so that I'm encouraged to keep it going.
10. As a user, I want a measured **Habit** to show its total against its **Daily goal** (for example "15/20 pages"), or just its total when it has no goal, so that I know how far I've got.
11. As a user, I want a **Weekly target** **Habit** to show how many **Days** it has been **Done** this **Week** against the target (for example "1/3 this week"), so that I know how many are left.
12. As a user, I want a greyed-out **Not due** section listing **Habits** not due today, so that I can see them without confusing them with today's work.
13. As a user, I want a **Weekly target** **Habit** whose target is already met this **Week** to appear under **Not due**, exactly as in the CLI's report, so that the two never disagree.
14. As a user, I want **Archived** **Habits** left out, as in the CLI's report, so that set-aside **Habits** don't clutter the window.
15. As a new user with no **Habits**, I want the window to say "No habits yet" and open the add form, so that I know what to do first.

### Recording

16. As a user, I want to tick the checkbox of an unmeasured **Habit** to record a **Check-in** for today, so that I can mark it **Done** in one click.
17. As a user, I want to untick it to remove today's **Check-in**, so that I can undo a mis-click.
18. As a user, I want a measured **Habit** to have no checkbox, so that I'm never shown a tick I can't take back.
19. As a user, I want to type an amount next to a measured **Habit** and press **Add** (or Enter) to record an **Entry** for today at the current time, so that I can log progress as I go.
20. As a user, I want a measured **Habit** to show as **Done** once its **Entries** reach its **Daily goal** (or after any **Entry** when it has no goal), so that the window follows the same rule as the CLI.
21. As a user, after logging an **Entry** I want a message naming exactly what was recorded and the `habit unlog <id>` command that removes it, so that I can fix a typo like 120 for 12.
22. As a user, I want the amount box cleared after a successful **Entry**, so that I can't add the same amount twice by accident.
23. As a user, I want an amount that isn't a number greater than zero to be refused with the CLI's message, so that bad data never gets in.

### Adding a Habit

24. As a user, I want an "Add habit" button that unfolds a form and folds it away again, so that the form only takes space when I need it.
25. As a user, I want to give the new **Habit** a name, so that I can recognise it.
26. As a user, I want to choose its **Schedule** as *Every day*, *On these weekdays* or *N days a week*, so that I can set any **Schedule** the CLI supports.
27. As a user, when I choose *On these weekdays* I want seven day checkboxes, so that I can pick the days.
28. As a user, when I choose *N days a week* I want a number box for the **Weekly target**, so that I can say how many.
29. As a user, I want an optional **Unit**, so that I can make the **Habit** measured.
30. As a user, I want an optional **Daily goal** that only applies when there's a **Unit**, so that I can't set a goal with nothing to measure.
31. As a user, I want the new **Habit** to appear in the report straight away, and the form to clear and fold, so that I can see it worked.
32. As a user, I want invalid input (an empty or duplicate name, no weekdays picked, a target outside 1 to 7, a goal of zero or less, a goal without a **Unit**) to be refused with the CLI's message, so that the two tools behave the same.

### Staying current

33. As a user, I want the report reloaded after every action, so that **Done**, totals and **Streaks** are always up to date.
34. As a user, I want the report reloaded when I click back into the window, so that changes I made with the CLI meanwhile appear.
35. As a user who leaves the window open past midnight, I want it to show the new **Day** when I come back to it, so that I never record onto yesterday by mistake.

### Errors and messages

36. As a user, I want messages shown in a status line at the bottom of the window, so that nothing pops up in my way.
37. As a user, I want error messages shown in red and worded exactly as the CLI words them, so that I recognise them.
38. As a user, I want a successful action's message (for example "Checked in Meditate on 2026-12-06.") shown in the same status line, so that I know it worked.
39. As a user, I want the previous message replaced by the next one, so that the status line always describes my last action.

## Implementation Decisions

- **One new seam: a view model.** A new module holds everything the window shows and everything a click does, as plain Python with no Tkinter. It is built on the existing `Tracker` from the domain module, a database path and a clock (a callable returning the current date and time), mirroring how the CLI's `main` takes `now` and `db_path` today.
- **View model interface (shape, not final names):**
  - a `refresh()` that re-reads the **Daily Report** for the current **Day** from the clock;
  - read-only state: the heading text, a list of due rows, a list of not-due rows, an empty-state flag, and the status message with whether it is an error;
  - each row carries what to draw: the **Habit** name, whether it is **Done**, whether it is measured (amount box, no checkbox), the progress text and the **Streak** text;
  - actions: `check_in(name)`, `uncheck(name)`, `log(name, amount_text)`, `add_habit(form)`, where `form` holds the add form's fields as entered. Each action calls the `Tracker`, sets the status message (catching `HabitError` as an error message), and refreshes.
- **Formatting is shared, not duplicated.** The CLI's progress text ("15/20 pages", "1/3 this week") and **Schedule** handling move to, or are reused from, one place that both the CLI and the view model call, so the two always word things the same. The CLI's output must not change.
- **The undo hint needs the new Entry's id.** Recording an **Entry** must make its id available (today the `Tracker` returns only a message), so the view model can say `habit unlog <id>`. The CLI's output for `habit log` stays the same.
- **Parsing the add form reuses the CLI's validation.** Weekday choices, the **Weekly target**, the **Unit** and the **Daily goal** go through the same `Tracker.add_habit` checks, so error wording matches. The form's three **Schedule** choices map to the existing **Schedule** settings: every day, a set of **Weekdays**, or a **Weekly target**.
- **An empty Weekdays set becomes a domain rule.** The CLI can't produce one, so the `Tracker` doesn't check for it today, but the form's seven checkboxes can all be left clear. `Tracker.add_habit` gains a check that refuses an empty **Weekdays** set, with a message such as "Pick at least one day of the week.", so the rule lives in the domain rather than the window.
- **A Daily goal without a Unit is prevented by the form.** The **Daily goal** box is disabled until a **Unit** is entered, so the `Tracker`'s CLI-worded message ("add --unit") never reaches the window.
- **Thin Tkinter layer.** A second new module builds the window with `ttk` widgets, draws the view model's state, and wires each widget to a view model action. It holds no rules of its own. It calls `refresh()` on the window's focus-in event and after each action.
- **Database location.** The app finds the database the same way the CLI does (`HABIT_TRACKER_DB`, otherwise `~/.habit-tracker.db`), through one shared function.
- **Entry points.** `habit-app` is declared as a GUI script in the project metadata, so Windows opens no console. The app module is runnable with `python -m`.
- **Standard library only.** Tkinter ships with Python, so the project's no-dependencies rule holds.
- No database schema changes. No new domain terms, so no glossary changes. No ADR: none of these decisions is hard to reverse.

## Testing Decisions

- **Good tests check what the user sees and what ends up in the database**, through the view model's public state and actions. They never look inside Tkinter widgets or private helpers.
- **The view model is tested test-first**, red-green-refactor, one behaviour at a time, against a temporary database and a fixed clock. Each user story above should be covered by at least one test, for example: tick then untick a **Habit**; log 12 then 10 against a goal of 20 and see **Done** with "22/20 pages"; log an amount and get the matching `habit unlog <id>` hint; add a **Weekdays** **Habit** and see it under **Not due** on an off day; the clock moving past midnight changes the heading and the report on `refresh()`; a check-in recorded through the CLI appears after `refresh()`.
- **Prior art:** the CLI tests drive `main` with a fixed `now` and a temporary `db_path` (see the shared CLI test helper). The view model tests follow the same pattern: fixed clock, temporary database, assertions on outcomes.
- **CLI regression:** the existing 85 tests must keep passing unchanged, which proves the shared formatting and the **Entry** id change didn't alter CLI output.
- **One smoke test for the window:** it builds the real window against a temporary database, hidden, lets it draw once, and destroys it. It is skipped when no display is available.

## Out of Scope

- Editing a **Habit**'s settings, renaming, **Archiving**, restoring and deleting from the window.
- Viewing or recording on past **Days**.
- Listing or removing **Entries** from the window (the status line points to `habit unlog`).
- An undo button.
- Custom styling, themes or colours beyond the red error text.
- A desktop shortcut, installer or packaged `.exe`.
- System tray icons, notifications or reminders.
- Any change to the CLI's behaviour or output.

## Further Notes

- This is the second run of the skills flow in this repo, and the first on existing code. The first run's glossary and ADR 0001 (settings take effect from the **Day** they change) apply unchanged: the app only shows today, so dated settings need no new handling.
- `pip install -e .` put `habit.exe` in a Scripts folder that isn't on PATH on the author's machine. `habit-app.exe` will land in the same place, so story 2's `python -m` route matters in practice.
