# 03: Backfilling and reports for past Days

**What to build:** I can record a **Check-in** for a past **Day** I forgot, and ask for the **Daily Report** of any past **Day**, which shows each **Streak** as it stood on that **Day**.

**Blocked by:** 02

**Status:** ready-for-agent

- [ ] `checkin NAME --day YYYY-MM-DD` records a **Check-in** on that **Day**
- [ ] A future **Day** is refused
- [ ] A **Day** before the **Habit**'s creation **Day** is refused
- [ ] A malformed date is refused with a clear message
- [ ] `report --day YYYY-MM-DD` reports that **Day**: what was due, what was **Done**, and the **Streak** as of that **Day** (later records don't count)
- [ ] `report --day` for a future **Day** is refused
- [ ] A **Day** runs local midnight to midnight: a `now` of 00:30 belongs to the new **Day**
- [ ] A backfilled **Check-in** that fills a gap repairs the **Streak**
