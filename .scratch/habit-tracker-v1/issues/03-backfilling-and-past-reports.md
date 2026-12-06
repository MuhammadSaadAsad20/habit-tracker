# 03: Backfilling and reports for past Days

**What to build:** I can record a **Check-in** for a past **Day** I forgot, and ask for the **Daily Report** of any past **Day**, which shows each **Streak** as it stood on that **Day**.

**Blocked by:** 02

**Status:** done

- [x] `checkin NAME --day YYYY-MM-DD` records a **Check-in** on that **Day**
- [x] A future **Day** is refused
- [x] A **Day** before the **Habit**'s creation **Day** is refused
- [x] A malformed date is refused with a clear message
- [x] `report --day YYYY-MM-DD` reports that **Day**: what was due, what was **Done**, and the **Streak** as of that **Day** (later records don't count)
- [x] `report --day` for a future **Day** is refused
- [x] A **Day** runs local midnight to midnight: a `now` of 00:30 belongs to the new **Day**
- [x] A backfilled **Check-in** that fills a gap repairs the **Streak**

## Comments

Implemented test-first through `main()` only (26 tests green). Three tests passed on first run because earlier tickets already gave the behaviour: the **Streak** as of a past **Day** (the walk starts from the report **Day**), the local-midnight boundary (the **Day** is taken from `now`), and **Streak** repair by backfilling.
