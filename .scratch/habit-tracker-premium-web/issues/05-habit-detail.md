# 05: Habit detail screen

**What to build:** A `#/habit/<id>` screen with:
- a back arrow
- a header showing icon, name, gem and Schedule line, with a `⋯` menu (Edit, Archive/Restore, Delete)
- stats: current and best Streak, completion over the last 30 due Days, and a 12-week heatmap that uses shape as well as colour
- today's progress, with Check in / Log buttons
- the selected Day's Entries, with remove buttons and Undo
- a Manage section with Edit, Archive/Restore and a red Delete

Delete opens one full-screen confirmation:
- it warns that history is deleted for good
- you type the Habit's name to confirm
- its buttons stay above the phone keyboard
- "Archive instead" is the main button

Stats come from a new `GET /api/habits/<id>/stats`, computed from the domain's rules so they agree with the report.

Spec: `.scratch/habit-tracker-premium-web/spec.md` (stories 20-23; audit §1.3, 1.7)

**Blocked by:** 02, 03

**Status:** done

- [x] Tests: stats' current Streak equals the report's; best Streak survives a break; the 30-day rate counts only due Days; Archived Days are excluded; the heatmap gives 84 Days with statuses; an unknown id gives 404
- [x] The detail screen, Entries list with Undo, Manage section and Delete confirmation work at 375×812, checked by hand with screenshots; the phone's back button returns to where you came from
- [x] All existing tests still pass

## Comments

- Closed: merged into `premium-web` at bd70fcd; code-review fixes merged at 8ed1ff9 (409 tests pass).
