# 06: Fixing mistakes

**What to build:** I can undo a **Check-in**, see a **Day**'s **Entries** for a **Habit**, and remove a single **Entry**. The **Daily Report** and **Streak** reflect the removal immediately.

**Blocked by:** 04

**Status:** ready-for-agent

- [ ] `uncheck NAME [--day YYYY-MM-DD]` removes that **Day**'s **Check-in**; it says so if there was none
- [ ] `entries NAME [--day YYYY-MM-DD]` lists the **Day**'s **Entries** with an id, time (if any) and quantity
- [ ] `unlog ID` removes that **Entry**; an unknown id is refused
- [ ] After a removal, `report` shows the corrected total, **Done** state and **Streak**
