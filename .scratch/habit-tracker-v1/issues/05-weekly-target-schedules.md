# 05: Weekly target Schedules

**What to build:** I can give a **Habit** a **Weekly target** (e.g. 3 times a **Week**). It shows as due each **Day** until that **Week**'s target is met, with "k/N this week" progress, and its **Streak** counts **Weeks**.

**Blocked by:** 02

**Status:** ready-for-agent

- [ ] `add NAME --weekly N` sets a **Weekly target**; N must be 1 to 7; `--weekly` with `--days` is refused
- [ ] **Weeks** run Monday to Sunday
- [ ] The **Habit** is due on a **Day** while fewer than N earlier **Days** of that **Week** were **Done**; the **Day** the target is met still shows as due and **Done**; later **Days** that **Week** show under "Not due"
- [ ] `report` shows "k/N this week" for it
- [ ] **Streak** counts consecutive **Weeks** whose target was met, shown in **Weeks**
- [ ] The current **Week** adds 1 if met and is skipped (not a break) if not
- [ ] A **Week** partly before the creation **Day** extends the **Streak** if met and is otherwise skipped
- [ ] Tests cross a Sunday → Monday boundary
