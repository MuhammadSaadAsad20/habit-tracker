# 09: Delete a Habit permanently

**What to build:** I can permanently delete a **Habit** and all its **Check-ins** and **Entries**, but only after typing its name to confirm.

**Blocked by:** 04

**Status:** ready-for-agent

- [ ] `delete NAME` prompts on stdin for the **Habit**'s name
- [ ] A matching answer (ignoring case) deletes the **Habit**, its settings history, **Check-ins** and **Entries**
- [ ] A non-matching or empty answer aborts with nothing deleted and a non-zero exit
- [ ] After deleting, the name is free to reuse and the **Habit** is gone from `report`
- [ ] Deleting an unknown **Habit** is refused
