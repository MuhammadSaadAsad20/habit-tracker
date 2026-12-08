# 07: Insights (was History)

**What to build:** An Insights tab with:
- a month calendar heatmap, each Day tinted by how much was Done and marked by shape (full, partial, none, nothing due)
- month navigation that never goes past this month
- a sticky week strip

Tapping a past Day opens `#/day/<date>`: an amber "Editing Wed 2 Dec · Back to today" banner over the same cards as Today. On those cards you can record and remove Check-ins and Entries with the CLI's rules (not before the Habit was created, not in the future, not while Archived). The month data comes from an endpoint that extends or replaces `GET /api/week`.

Spec: `.scratch/habit-tracker-premium-web/spec.md` (stories 30-31; audit §1.10, 1.11, 3.7)

**Blocked by:** 04

**Status:** done

- [x] Tests: per-Day done/due counts for a month match the daily reports; future Days have no counts; refusals keep the domain's rules with app wording
- [x] The heatmap, Day view banner and backfill work at 375×812, checked by hand with screenshots
- [x] All existing tests still pass

## Comments

- Closed: merged into `premium-web` at 05abf7b; code-review fixes merged at 8ed1ff9 (409 tests pass).
