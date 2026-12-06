# 09: Delete a Habit permanently

**What to build:** I can permanently delete a **Habit** and all its **Check-ins** and **Entries**, but only after typing its name to confirm.

**Blocked by:** 04

**Status:** done

- [x] `delete NAME` prompts on stdin for the **Habit**'s name
- [x] A matching answer (ignoring case) deletes the **Habit**, its settings history, **Check-ins** and **Entries**
- [x] A non-matching or empty answer aborts with nothing deleted and a non-zero exit
- [x] After deleting, the name is free to reuse and the **Habit** is gone from `report`
- [x] Deleting an unknown **Habit** is refused

## Comments

Implemented test-first through `main()` only (73 tests green). The test helper can now type into stdin.

- The confirmation ignores case and surrounding spaces. An empty answer, or end of input, aborts.
- An unknown **Habit** is refused before the prompt appears.
- `main()` can't show that the deleted history is really gone, because a re-added **Habit** gets a new id and old rows would stay invisible either way. I checked by hand instead: after deleting a **Habit** with settings, an archive period, a **Check-in** and an **Entry**, every table was empty. The cascade depends on SQLite foreign keys being turned on in the storage module.
