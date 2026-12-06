# 05: Add a Habit from the window

**What to build:** An "Add habit" button unfolds a form and folds it away again. The form has a name, a **Schedule** choice of *Every day*, *On these weekdays* (showing seven day checkboxes) or *N days a week* (showing a number box for the **Weekly target**), an optional **Unit**, and an optional **Daily goal** that is disabled until a **Unit** is entered. Submitting adds the **Habit**, which appears in the report straight away; the form clears and folds. Invalid input (blank or duplicate name, no weekdays picked, a target outside 1 to 7, a goal of zero or less) is refused with the domain's message in red. When there are no **Habits** yet, the form starts unfolded.

Spec: `.scratch/habit-tracker-window-app/spec.md` (stories 24-32, 15)

**Blocked by:** 02

**Status:** done

- [x] View model tests: each **Schedule** choice adds a **Habit** with the matching settings (check against what the CLI's `habit list` shows)
- [x] View model tests: a **Weekdays** **Habit** added on an off day appears under **Not due**
- [x] View model tests: blank name, duplicate name, no weekdays, target 0 or 8, goal 0 are each refused with the domain's message and add nothing
- [x] The window's form shows the right fields per **Schedule** choice, disables **Daily goal** until there's a **Unit**, clears and folds after success, and starts unfolded when empty
- [x] All existing tests still pass

## Comments

Built test-first in 6d89cb6 and 00cccf0, merged in 481f643. The form lives in `add_form.py`. Review fixes (8e8b80d): Schedule choice is an Enum, clearing the Unit empties the Daily goal, and a non-numeric goal gets the Daily goal message. Integration branch `window-app`, 159 tests green.
