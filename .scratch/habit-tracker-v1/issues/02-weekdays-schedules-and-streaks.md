# 02: Weekdays Schedules and Streaks

**What to build:** I can give a **Habit** a **Weekdays** **Schedule** (e.g. Mon/Wed/Fri) when adding it. The **Daily Report** splits into "Due" and "Not due" sections, and every due **Habit** shows its **Streak** in **Days**.

**Blocked by:** 01

**Status:** ready-for-agent

- [ ] `add NAME --days mon,wed,fri` sets a **Weekdays** **Schedule**; an invalid day name is refused
- [ ] `report` lists **Habits** not due today under "Not due"
- [ ] A **Check-in** on a **Day** the **Habit** isn't due is accepted and shown under "Not due", but neither extends nor breaks the **Streak**
- [ ] **Streak** counts consecutive due **Days** that were **Done**, walking back from today
- [ ] **Days** the **Habit** isn't due are skipped
- [ ] Today adds 1 if **Done** and is skipped (not a break) if not yet **Done**
- [ ] The walk stops at the **Habit**'s creation **Day**
- [ ] Tests cover a Mon/Wed/Fri **Habit** across a weekend and a missed due **Day** resetting the **Streak**
