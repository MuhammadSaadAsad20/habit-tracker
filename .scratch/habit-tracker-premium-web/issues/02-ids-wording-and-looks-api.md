# 02: Ids in the API, app wording, and smarter looks

**What to build:** Server-side groundwork for the redesign:
- **Ids:** address Habits by id in every API URL (`/api/habits/<id>`, plus archive, restore and delete), and include `id` in report rows and the habits list, so a "/" in a name no longer breaks anything. Update the current JS calls to use ids so today's app keeps working.
- **Wording:** `wording.py` produces app wording with friendly dates and amounts. No database ids and no ISO dates in messages ("Removed 15 pages", "Gym done · today", "Updated Stretch").
- **Preview:** the Schedule preview endpoint answers 200 `{description, problem}` instead of 400 while typing.
- **Looks:** a look is a gem (one of 8 named gems, stored as hex) plus a Lucide icon name. Add an `icon` column to `habit_looks`, migrating in place. Automatic looks pick icon and gem from keywords in the name, falling back to id, through one function used for add, edit and CLI-made Habits. Expose the gem list and icon choices for the picker. Existing emoji looks still come through.

Spec: `.scratch/habit-tracker-premium-web/spec.md` (stories 7, 28, 29, 32; Implementation Decisions on ids, looks, wording)

**Blocked by:** None (can start immediately)

**Status:** done

- [x] Tests: a Habit named "Push/pull day" can be edited, archived, restored and deleted by id; unknown ids give 404
- [x] Tests: the report and the habits list carry `id`
- [x] Tests: no success message contains `#<digits>` or a `YYYY-MM-DD` date; past-Day messages use friendly dates
- [x] Tests: the preview answers 200 with `problem` for invalid input
- [x] Tests: "Read" gets a book icon, "Run" footprints, "Drink water" a droplet, for both new and CLI-made Habits; an existing database without the `icon` column upgrades; explicit picks are kept; reset to automatic works
- [x] Old tests that pinned name URLs or ISO-dated messages are updated, and listed in the ticket comments
- [x] The current app still works end to end in a browser, checked by hand
- [x] All existing tests still pass

## Comments

- Closed: merged into `premium-web` at e6c8f3d; code-review fixes merged at 8ed1ff9 (409 tests pass).
