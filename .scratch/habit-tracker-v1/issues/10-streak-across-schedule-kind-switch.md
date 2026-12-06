# 10: Streak when a Habit switches Schedule kind

**What to build:** Decide and implement what a **Habit**'s **Streak** does when its **Schedule** switches between **Weekdays** and a **Weekly target**, since the **Streak** changes from **Days** to **Weeks** (or back).

**Blocked by:** 07

**Status:** done

Confirmed rule (2026-12-06): after a switch, the **Streak** counts only from the switch **Day** onward, in the new kind's unit.

- [x] Rule confirmed by the user (then set Status to ready-for-agent)
- [x] After a switch, the **Streak** follows the confirmed rule in `report`, including `report --day` for **Days** before and after the switch

## Comments

From ticket 07: the weekly **Streak** walk currently stops at the first **Week** before a switch from **Weekdays** (to avoid a crash). That is the proposed rule for that direction. The **Weekly target** → **Weekdays** direction is untested: the daily walk judges earlier **Days** with weekly due-ness, which is probably not what's wanted.

Done. Implemented test-first through `main()` only (75 tests green).

- **Weekdays → Weekly target**: the ticket 07 stopgap already did this. The weekly walk stops at the first **Week** without a **Weekly target**. The new test passed on first run and now pins the behaviour down.
- **Weekly target → Weekdays**: the test failed (Streak 6 instead of 2) because the daily walk counted **Days** from the weekly period. The daily walk now stops at the first **Day** that was under a **Weekly target**.
- `report --day` for a **Day** before the switch still shows the old kind's **Streak**, as it stood then.
- A switch in the middle of a **Week** leaves that **Week** as the earliest one the weekly walk looks at. Any **Days** in it that were **Done** before the switch still count towards "k/N this week".
