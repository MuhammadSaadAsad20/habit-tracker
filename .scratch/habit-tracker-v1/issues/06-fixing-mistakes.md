# 06: Fixing mistakes

**What to build:** I can undo a **Check-in**, see a **Day**'s **Entries** for a **Habit**, and remove a single **Entry**. The **Daily Report** and **Streak** reflect the removal immediately.

**Blocked by:** 04

**Status:** done

- [x] `uncheck NAME [--day YYYY-MM-DD]` removes that **Day**'s **Check-in**; it says so if there was none
- [x] `entries NAME [--day YYYY-MM-DD]` lists the **Day**'s **Entries** with an id, time (if any) and quantity
- [x] `unlog ID` removes that **Entry**; an unknown id is refused
- [x] After a removal, `report` shows the corrected total, **Done** state and **Streak**

## Comments

Implemented test-first through `main()` only (48 tests green). Entries with no time show as `--:--` and are listed after timed ones. Entry ids are unique across all **Habits**, so `unlog ID` needs no **Habit** name.
