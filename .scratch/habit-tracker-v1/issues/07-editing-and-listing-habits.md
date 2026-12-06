# 07: Editing Habits and listing them

**What to build:** I can change a **Habit**'s **Schedule**, **Unit** and **Daily goal**, with each change taking effect from the **Day** it is made so past **Days** keep being judged by the old settings (ADR 0001). I can rename a **Habit** and keep its history, and list all my **Habits** with their settings.

**Blocked by:** 04, 05

**Status:** ready-for-agent

- [ ] `edit NAME` accepts `--days`, `--weekly N`, `--daily`, `--unit`/`--no-unit` and `--goal`/`--no-goal`
- [ ] Changes apply from the **Day** of `now`; a past **Day**'s due, **Done** and **Streak** use the settings in force on that **Day**
- [ ] A second change on the same **Day** replaces that **Day**'s settings
- [ ] Raising the **Daily goal** today doesn't un-**Done** yesterday
- [ ] A **Weekly target** **Week** is judged by the target in force on its last **Day** (or on the report **Day** for the current **Week**)
- [ ] `edit NAME --rename NEW` renames, keeping all history and the **Streak**; a taken name (any case) is refused
- [ ] `list` shows each **Habit** with its current **Schedule**, **Unit** and **Daily goal**
- [ ] Switching between **Weekdays** and **Weekly target** is allowed, but its **Streak** behaviour is left to ticket 10
