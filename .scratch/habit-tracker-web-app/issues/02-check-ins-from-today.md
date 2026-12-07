# 02: Check in from the Today tab, with confetti

**What to build:** Each unmeasured due card has a big round button: tap to record a **Check-in** for today, tap again to remove it. The card turns to its filled **Done** look, the counter and **Streak** update, a toast shows the domain's message (errors in red), and when the last due **Habit** becomes **Done** a confetti burst and a short cheer play (respecting `prefers-reduced-motion`).

Spec: `.scratch/habit-tracker-web-app/spec.md` (stories 8, 10, 11, 30)

**Blocked by:** 01

**Status:** done

- [x] API tests: checking in makes the row done and extends its **Streak**; unchecking reverses it; messages match the domain's wording; errors come back as 400 with the domain's message and change nothing
- [x] API test: the report says when every due **Habit** is **Done**, so the page knows when to celebrate
- [x] The button, Done look, toast and confetti work, checked by hand at phone size, with a screenshot in the comments
- [x] All existing tests still pass

## Comments

Built test-first in 91256ff and 4ab041c, merged in 0298608. The report carries an `all_done` flag for the celebration. Hand check: `screenshots/02-checkins.png`. Code review fixes merged in c07c75e. Integration branch `web-app`, 268 tests green.
