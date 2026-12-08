# 05: Edit, Archive, restore and delete Habits

**What to build:** Tapping a **Habit** in the Habits tab opens an edit sheet: rename it, change its emoji and colour, change its **Schedule**, **Unit** or **Daily goal** (from today on, as the CLI does), or remove its **Unit** or **Daily goal**. The sheet has **Archive** (or **Restore** for an **Archived** **Habit**) and **Delete**; delete asks you to type the **Habit**'s name and warns its history goes for good. Messages that point at CLI commands (archive's "Restore it with: habit restore ...", the Archived-record refusal's hint) are reworded for the app by the API.

Spec: `.scratch/habit-tracker-web-app/spec.md` (stories 21-23, 31)

**Blocked by:** 04

**Status:** done

- [x] API tests: renaming keeps history; changing the **Schedule**, **Unit** or **Daily goal** takes effect from today and a past **Day**'s report keeps the old settings; removing the **Unit** drops the goal; "nothing to change" is reported as the domain words it; edit errors are refused with the domain's message
- [x] API tests: archive hides the **Habit** from the report and lists it as **Archived**; restore brings it back; the reworded messages contain no `habit ` command
- [x] API tests: delete is refused unless the typed name matches (case-insensitive) and then removes the **Habit**, its history and its looks
- [x] The edit sheet, archive/restore and delete confirmation work, checked by hand at phone size, with a screenshot in the comments
- [x] All existing tests still pass

## Comments

Built test-first in f475df0 and 36162e6, merged in ccf0c59. `web/wording.py` rewords CLI-command messages for every endpoint. Hand check: `screenshots/05-edit.png`, `05-delete.png`. Code review fixes merged in c07c75e. Integration branch `web-app`, 268 tests green.
