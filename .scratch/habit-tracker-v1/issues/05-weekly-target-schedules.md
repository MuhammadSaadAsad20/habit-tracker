# 05: Weekly target Schedules

**What to build:** I can give a **Habit** a **Weekly target** (e.g. 3 times a **Week**). It shows as due each **Day** until that **Week**'s target is met, with "k/N this week" progress, and its **Streak** counts **Weeks**.

**Blocked by:** 02

**Status:** done

- [x] `add NAME --weekly N` sets a **Weekly target**; N must be 1 to 7; `--weekly` with `--days` is refused
- [x] **Weeks** run Monday to Sunday
- [x] The **Habit** is due on a **Day** while fewer than N earlier **Days** of that **Week** were **Done**; the **Day** the target is met still shows as due and **Done**; later **Days** that **Week** show under "Not due"
- [x] `report` shows "k/N this week" for it
- [x] **Streak** counts consecutive **Weeks** whose target was met, shown in **Weeks**
- [x] The current **Week** adds 1 if met and is skipped (not a break) if not
- [x] A **Week** partly before the creation **Day** extends the **Streak** if met and is otherwise skipped
- [x] Tests cross a Sunday → Monday boundary

## Comments

Implemented test-first through `main()` only (43 tests green). Two tests passed on first run. The current-**Week** rule was already in place from the first **Streak** cycle. The partly-before-creation rule can't yet be told apart from simply breaking the **Streak**, because no **Week** exists before the creation **Week**. It starts to matter with archiving (ticket 08), which should add a test where the difference shows.

I got the expected values wrong in the first two **Streak** tests and corrected them before implementing: "1/2" should have been "2/2", and one report fell on a **Day** the **Habit** was not due.
