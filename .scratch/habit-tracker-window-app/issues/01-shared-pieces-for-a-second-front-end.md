# 01: Prepare the shared pieces for a second front end

**What to build:** Make the app easy to add without changing how the CLI behaves. The progress and **Streak** text the CLI prints in its **Daily Report** (for example "15/20 pages", "1/3 this week", "streak 2 days") and the way the database location is found (`HABIT_TRACKER_DB`, otherwise the home-folder file) each live in one place that both the CLI and a future app can call. Recording an **Entry** makes the new **Entry**'s id available to the caller. Adding a **Habit** with an empty **Weekdays** set is refused by the domain with "Pick at least one day of the week."

Spec: `.scratch/habit-tracker-window-app/spec.md`

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] Progress text and **Streak** text for a report line come from one shared function used by the CLI
- [ ] The database location comes from one shared function used by the CLI
- [ ] Recording an **Entry** gives the caller the new **Entry**'s id as well as its message
- [ ] `Tracker.add_habit` refuses an empty **Weekdays** set with "Pick at least one day of the week.", covered by a test
- [ ] Every existing CLI test passes unchanged; `habit log` and `habit report` print exactly what they did before
