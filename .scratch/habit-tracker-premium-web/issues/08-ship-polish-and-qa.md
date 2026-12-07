# 08: Ship: polish, full QA and README

**What to build:** A finishing pass over the whole app.
- **Screens:** walk every screen and flow at 375×812 and 430×932 against a seeded temporary database with awkward names (a 40-character name, "Push/pull day", `<img src=x onerror=alert(1)>`). Fix anything rough: spacing, alignment, motion, contrast, focus, tap sizes, empty and error states, console errors.
- **Install:** check that a home-screen install shows the dark icon and status bar.
- **Docs:** update `README.md` with the web app: how to start it, how to open it on a phone, and the security notes.
- **Report:** collect final screenshots for the PR.

Spec: `.scratch/habit-tracker-premium-web/spec.md` (all stories)

**Blocked by:** 04, 05, 06, 07

**Status:** ready-for-agent

- [ ] A QA checklist covering every story is in this ticket's comments, each item ticked with how it was checked
- [ ] No console errors on any screen; no text below 4.5:1 contrast; no target under 44px
- [ ] README documents `habit-web`, `python -m habit_tracker.web`, `--local` and `--port`, phone access, and the security model
- [ ] Final screenshots in `screenshots/`
- [ ] All tests pass
