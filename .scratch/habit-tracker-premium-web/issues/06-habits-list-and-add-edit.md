# 06: Habits list and the Add / Edit dialog

**What to build:** The Habits tab lists Active and Archived Habits. Each row shows its icon, name, a `habit list`-worded Schedule description, a chevron and a `⋯` menu (Edit, Archive/Restore, Delete). Archived rows have an inline Restore pill. Tapping a row opens Habit detail.

Add and Edit share a full-height dialog:
- a sticky Save/Cancel footer
- the name
- the Schedule as a segmented control (Every day / On these weekdays with day chips / N days a week with a stepper)
- a "Measure it?" toggle revealing Unit and Daily goal
- a compact "Look" row that opens an icon and gem picker sheet, with "Automatic"
- the quiet live Schedule preview

Errors show under their field in the domain's wording, and focus moves to the first invalid field. An edit sends only the fields that changed. Archive and Delete are not in the form.

Spec: `.scratch/habit-tracker-premium-web/spec.md` (stories 24-29; audit §1.4, 1.8, 1.9, 4.12)

**Blocked by:** 02, 03

**Status:** done

- [x] Every Schedule choice, Unit and goal can be added and edited; a rename keeps history; invalid input shows the domain message under the right field. Checked by hand, with screenshots
- [x] Save is visible without scrolling at 375×812, including with the keyboard open
- [x] Any server change is covered test-first; all existing tests still pass

## Comments

- Closed: merged into `premium-web` at c2cf492; code-review fixes merged at 8ed1ff9 (409 tests pass).
