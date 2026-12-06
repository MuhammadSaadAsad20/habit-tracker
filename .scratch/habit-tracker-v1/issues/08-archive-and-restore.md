# 08: Archive and restore

**What to build:** I can **Archive** a **Habit** to set it aside (hidden from the **Daily Report**, history kept, name kept) and restore it later. While **Archived** it isn't due and takes no records, so its **Streak** picks up where it left off.

**Blocked by:** 05, 07

**Status:** done

- [x] `archive NAME` and `restore NAME`; archiving an **Archived** **Habit**, or restoring an active one, says so
- [x] An **Archived** **Habit** is absent from `report`
- [x] `checkin` and `log` on an **Archived** **Habit** are refused with a hint to restore it
- [x] An **Archived** **Habit** keeps its name: `add` with that name is refused
- [x] **Days** while **Archived** are not due, so a **Weekdays** **Streak** resumes after restore
- [x] A **Weekly target** **Week** with any **Archived** **Day** extends the **Streak** if met and otherwise leaves it unchanged
- [x] A past `report --day` respects when the **Habit** was **Archived**
- [x] `list` shows **Archived** **Habits** in a separate section

## Comments

From ticket 05: the rule "a **Week** partly before creation extends the **Streak** if met, otherwise is skipped" has a test, but nothing can yet show it differs from breaking the **Streak**. When adding archive periods, include a test where a partial **Week** that misses its target sits between two met **Weeks**, so skipping and breaking give different **Streaks**.

Done. Implemented test-first through `main()` only (69 tests green).

- The requested test is `test_a_partly_archived_week_that_missed_its_target_is_skipped`: a partly **Archived** **Week** that misses its target sits between two met **Weeks**. It failed (Streak 1) before the partial-**Week** rule and passes (Streak 2) after, so it now tells skipping apart from breaking. The rule also covers **Weeks** partly before creation.
- Recording is refused when the **Habit** is **Archived** now, or was **Archived** on the **Day** being recorded.
- Archiving and restoring on the same **Day** leaves no **Archived** **Days**. Removing records (`uncheck`, `unlog`) and `edit` still work on an **Archived** **Habit**; the spec didn't cover them.
- Tests that passed on first run: the name kept while **Archived** (names were already unique), and past reports (the report already skipped **Archived** **Days**).
