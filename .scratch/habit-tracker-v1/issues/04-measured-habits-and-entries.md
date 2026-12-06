# 04: Measured Habits: Unit, Daily goal and Entries

**What to build:** I can give a **Habit** a **Unit** and an optional **Daily goal**, then record timestamped **Entries** with quantities. A measured **Habit** is **Done** when its **Entries** reach the **Daily goal** (or on any **Entry** if there's no goal, or on a **Check-in**), and the **Daily Report** shows the **Day**'s total against the goal.

**Blocked by:** 03

**Status:** ready-for-agent

- [ ] `add NAME --unit UNIT [--goal QTY]` creates a measured **Habit**; `--goal` without `--unit` is refused
- [ ] `log NAME QTY` records an **Entry** at the time of `now`
- [ ] Several **Entries** on one **Day** are summed
- [ ] Decimal quantities are accepted; zero and negative quantities are refused
- [ ] `log` on a **Habit** without a **Unit** is refused with a hint to `checkin` or add a **Unit**
- [ ] `log NAME QTY --day YYYY-MM-DD [--time HH:MM]` backfills with the same **Day** limits as ticket 03; the time is optional
- [ ] **Done** follows the glossary: **Check-in**, or total reaches the **Daily goal**, or any **Entry** when there's no goal
- [ ] `report` shows a measured **Habit**'s total and **Daily goal** in its **Unit** (e.g. "12/20 pages")
- [ ] **Streak** uses the measured **Done** rule
