# 06: History tab: look back and backfill

**What to build:** The History tab has a week strip (with arrows to move a week back or forward, never past today) and a date picker. Each **Day** in the strip shows a small dot coloured by how much was **Done**. Picking a **Day** shows its **Daily Report** with the same cards as Today, where you can record or remove **Check-ins** and record or remove **Entries** for that **Day**, with the CLI's rules (not before the **Habit** was created, not in the future, not while **Archived**).

Spec: `.scratch/habit-tracker-web-app/spec.md` (stories 26-29)

**Blocked by:** 02, 03

**Status:** done

- [x] API tests: the report for a past **Day** matches `habit report --day`; check-ins and **Entries** on a past **Day** are recorded on that **Day**; a **Day** before creation, a future **Day**, and an **Archived** **Day** are each refused with the domain's message (reworded where it names a CLI command)
- [x] API test: a week summary gives, per **Day**, how many due **Habits** were **Done** out of how many were due
- [x] The week strip, date picker and past-**Day** cards work, checked by hand at phone size, with a screenshot in the comments
- [x] All existing tests still pass

## Comments

Built test-first in 7b22ad2 and 3b1549c, merged in 5d2ad4b. New `GET /api/week`; past-Day Entries have no time, like `habit log --day`. Hand check: `screenshots/06-history.png`. Code review fixes merged in c07c75e. Integration branch `web-app`, 268 tests green.
