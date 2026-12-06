# 08: Archive and restore

**What to build:** I can **Archive** a **Habit** to set it aside (hidden from the **Daily Report**, history kept, name kept) and restore it later. While **Archived** it isn't due and takes no records, so its **Streak** picks up where it left off.

**Blocked by:** 05, 07

**Status:** ready-for-agent

- [ ] `archive NAME` and `restore NAME`; archiving an **Archived** **Habit**, or restoring an active one, says so
- [ ] An **Archived** **Habit** is absent from `report`
- [ ] `checkin` and `log` on an **Archived** **Habit** are refused with a hint to restore it
- [ ] An **Archived** **Habit** keeps its name: `add` with that name is refused
- [ ] **Days** while **Archived** are not due, so a **Weekdays** **Streak** resumes after restore
- [ ] A **Weekly target** **Week** with any **Archived** **Day** extends the **Streak** if met and otherwise leaves it unchanged
- [ ] A past `report --day` respects when the **Habit** was **Archived**
- [ ] `list` shows **Archived** **Habits** in a separate section

## Comments

From ticket 05: the rule "a **Week** partly before creation extends the **Streak** if met, otherwise is skipped" has a test, but nothing can yet show it differs from breaking the **Streak**. When adding archive periods, include a test where a partial **Week** that misses its target sits between two met **Weeks**, so skipping and breaking give different **Streaks**.
