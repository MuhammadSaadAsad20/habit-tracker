# Habit Tracking

A personal, single-person command-line tool for recording the things you mean to do repeatedly and seeing how consistently you do them.

## Habits

**Habit**:
A named action you intend to repeat, such as "Read" or "Floss". Its name is unique, ignoring case, and is how you refer to it.
_Avoid_: Goal, task, routine

**Schedule**:
When a **Habit** is due. Either **Weekdays** or a **Weekly target**; a new **Habit** is due on all seven **Weekdays** unless told otherwise. A change to a **Habit**'s **Schedule**, **Unit** or **Daily goal** takes effect from the **Day** it is made; earlier **Days** are judged by the settings in force on them.
_Avoid_: Frequency, recurrence

**Weekdays**:
A kind of **Schedule** naming the days of the week a **Habit** is due, such as Mon/Wed/Fri. "Daily" means all seven.

**Weekly target**:
A kind of **Schedule** asking for a **Habit** to be **Done** on N days of a **Week**, on any days. Such a **Habit** is due every **Day** of a **Week** until the target is met.
_Avoid_: Quota, times per week

**Unit**:
What a measured **Habit** is counted in, such as pages or km. Only a **Habit** with a **Unit** takes **Entries**.

**Daily goal**:
The quantity, in the **Habit**'s **Unit**, that makes the **Habit** **Done** for a **Day**. Optional.
_Avoid_: Target (reserved for **Weekly target**)

**Archived**:
A **Habit** set aside: hidden from the **Daily Report**, its **Check-ins** and **Entries** kept, and able to be restored. While Archived it is not due and takes no records, so its **Streak** resumes where it left off on restore. Distinct from deleting a **Habit**, which removes it and its history for good. An Archived **Habit** keeps its name.
_Avoid_: Paused, hidden, inactive

## Recording

**Check-in**:
A yes/no record that a **Habit** was done on a given **Day**. At most one per **Habit** per **Day**; any **Habit** can take one.
_Avoid_: Completion, tick, log

**Entry**:
A positive quantity in the **Habit**'s **Unit**, recorded at a moment in time, such as 12 pages at 21:40. A **Habit** can have several per **Day**.
_Avoid_: Log, record, measurement

**Done**:
A **Habit** is Done for a **Day** when it has a **Check-in** that **Day**, or its **Entries** that **Day** reach the **Daily goal**, or (with no **Daily goal**) it has any **Entry** that **Day**.

## Time

**Day**:
A calendar day in local time, midnight to midnight. **Check-ins** and **Entries** may be recorded for past **Days** back to the **Day** the **Habit** was created, never future ones, and on **Days** the **Habit** isn't due.

**Week**:
Monday to Sunday.

## Reporting

**Daily Report**:
An on-demand summary of one **Day** (today unless asked otherwise): each **Habit** due that **Day**, whether it is **Done**, its quantity against its **Daily goal**, and its **Streak**; **Habits** not due that **Day** are listed apart.
_Avoid_: Summary, digest

**Streak**:
How long a **Habit** has been kept up without a break, up to the present. For **Weekdays**, the run of consecutive due **Days** that were **Done**; for a **Weekly target**, the run of consecutive **Weeks** whose target was met. The current **Day** or **Week** can extend a **Streak** but never breaks it before it ends. A **Week** in which the **Habit** was **Archived** on any **Day** extends the **Streak** if its target was met and otherwise leaves it unchanged. When a **Habit** switches between **Weekdays** and a **Weekly target**, its **Streak** counts only from the switch onward.
_Avoid_: Chain, run
