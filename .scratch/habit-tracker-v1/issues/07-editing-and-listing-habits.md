# 07: Editing Habits and listing them

**What to build:** I can change a **Habit**'s **Schedule**, **Unit** and **Daily goal**, with each change taking effect from the **Day** it is made so past **Days** keep being judged by the old settings (ADR 0001). I can rename a **Habit** and keep its history, and list all my **Habits** with their settings.

**Blocked by:** 04, 05

**Status:** done

- [x] `edit NAME` accepts `--days`, `--weekly N`, `--daily`, `--unit`/`--no-unit` and `--goal`/`--no-goal`
- [x] Changes apply from the **Day** of `now`; a past **Day**'s due, **Done** and **Streak** use the settings in force on that **Day**
- [x] A second change on the same **Day** replaces that **Day**'s settings
- [x] Raising the **Daily goal** today doesn't un-**Done** yesterday
- [x] A **Weekly target** **Week** is judged by the target in force on its last **Day** (or on the report **Day** for the current **Week**)
- [x] `edit NAME --rename NEW` renames, keeping all history and the **Streak**; a taken name (any case) is refused
- [x] `list` shows each **Habit** with its current **Schedule**, **Unit** and **Daily goal**
- [x] Switching between **Weekdays** and **Weekly target** is allowed, but its **Streak** behaviour is left to ticket 10

## Comments

Implemented test-first through `main()` only (60 tests green).

- `--no-unit` also drops the **Daily goal**, since a goal can't exist without a **Unit**. An edit that changes nothing but the name writes no new settings row.
- Several tests passed on first run. The **Unit**/goal flags and same-**Day** replacement were built ahead of their tests in the previous cycle, the "target on the **Week**'s last **Day**" rule was already in `_weekly_streak` from ticket 05, and edit reuses add's validation.
- Switching from **Weekdays** to a **Weekly target** crashed the report (`int >= None` in the weekly **Streak** walk). The walk now stops at the first **Week** without a **Weekly target**, which matches the rule ticket 10 proposes. Ticket 10 should confirm or replace this, and also cover the other direction (**Weekly target** → **Weekdays**), which doesn't crash but hasn't been checked.
