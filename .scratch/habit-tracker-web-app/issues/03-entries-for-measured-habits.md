# 03: Record, undo and fix Entries

**What to build:** Each measured due card shows a progress bar towards its **Daily goal** and a **+** button that opens a number pad sheet to record an **Entry** for today at the current time. A toast names what was recorded with an **Undo** button that removes that **Entry**. Tapping the card's progress opens a sheet listing that **Day**'s **Entries** (time and amount) with a remove button on each. Amounts that aren't a number greater than zero are refused with the CLI's message.

Spec: `.scratch/habit-tracker-web-app/spec.md` (stories 9, 16-18, 30)

**Blocked by:** 01

**Status:** ready-for-agent

- [ ] API tests: recording 12 then 10 against a goal of 20 gives "22/20 pages" and done; a measured **Habit** with no goal is done after one **Entry**; the response carries the new **Entry**'s id
- [ ] API tests: removing an **Entry** by id undoes it; listing a **Day**'s **Entries** returns their ids, times and amounts; removing an unknown id is a 400 with the domain's message
- [ ] API tests: "abc", "0" and "-3" are refused with the CLI's wording and record nothing
- [ ] The report gives what the progress bar needs (total and goal), and the bar, number pad, Undo toast and Entries sheet work, checked by hand at phone size, with a screenshot in the comments
- [ ] All existing tests still pass
