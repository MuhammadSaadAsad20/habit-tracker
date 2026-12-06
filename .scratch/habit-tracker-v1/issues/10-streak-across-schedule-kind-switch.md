# 10: Streak when a Habit switches Schedule kind

**What to build:** Decide and implement what a **Habit**'s **Streak** does when its **Schedule** switches between **Weekdays** and a **Weekly target**, since the **Streak** changes from **Days** to **Weeks** (or back).

**Blocked by:** 07

**Status:** needs-info

Proposed rule (from the spec, awaiting confirmation): after a switch, the **Streak** counts only from the switch **Day** onward, in the new kind's unit.

- [ ] Rule confirmed by the user (then set Status to ready-for-agent)
- [ ] After a switch, the **Streak** follows the confirmed rule in `report`, including `report --day` for **Days** before and after the switch

## Comments

From ticket 07: the weekly **Streak** walk currently stops at the first **Week** before a switch from **Weekdays** (to avoid a crash). That is the proposed rule for that direction. The **Weekly target** → **Weekdays** direction is untested: the daily walk judges earlier **Days** with weekly due-ness, which is probably not what's wanted.
