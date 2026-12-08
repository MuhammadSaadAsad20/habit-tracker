# 08: Ship: polish, full QA and README

**What to build:** A finishing pass over the whole app.
- **Screens:** walk every screen and flow at 375×812 and 430×932 against a seeded temporary database with awkward names (a 40-character name, "Push/pull day", `<img src=x onerror=alert(1)>`). Fix anything rough: spacing, alignment, motion, contrast, focus, tap sizes, empty and error states, console errors.
- **Install:** check that a home-screen install shows the dark icon and status bar.
- **Docs:** update `README.md` with the web app: how to start it, how to open it on a phone, and the security notes.
- **Report:** collect final screenshots for the PR.

Spec: `.scratch/habit-tracker-premium-web/spec.md` (all stories)

**Blocked by:** 04, 05, 06, 07

**Status:** done

- [x] A QA checklist covering every story is in this ticket's comments, each item ticked with how it was checked
- [x] No console errors on any screen; no text below 4.5:1 contrast; no target under 44px
- [x] README documents `habit-web`, `python -m habit_tracker.web`, `--local` and `--port`, phone access, and the security model
- [x] Final screenshots in `screenshots/`
- [x] All tests pass

## Comments

### QA checklist (branch `premium-08`)

**Setup.** A throwaway server: `HABIT_TRACKER_DB=<scratchpad>/p08/qa.db python -m habit_tracker.web --local --port 8808`, never port 8765 or the real database. The database was seeded through the CLI (`scratchpad/seed08.py`) with 45 days of random history and these Habits:
- daily: Meditate, Floss
- measured: Read (pages, goal 20) and Run (km, no goal)
- a Weekly target: Gym ×3
- Weekdays: "Push/pull day" (Mon/Wed/Fri) and a 40-character name, "Stretch hamstrings and calves after runs" (Mon–Fri)
- `<img src=x onerror=alert(1)>`
- Journal, Archived two weeks ago

A second run used an empty database.

**How each check was done.**
- **Browser:** every screen was walked in the Claude Browser pane at 375×812 and 430×932.
- **Script:** an in-page script checked each screen and each open dialog for three things:
  - text contrast against the composited background, flagging anything under 4.5:1
  - targets under 44×44 px, counting `::before` hit-area extensions
  - horizontal overflow
- **Screenshots:** final shots came from headless Chrome over the DevTools protocol (`scratchpad/shot08.py`, reduced motion on, so no frame is caught mid-animation). The same run collected console errors.
- **Tests:** `python -m pytest`.

**Stories.**

- [x] **1** Only the app's files are served: `test_path_tricks_get_404_and_never_leak_a_file` (`..%5c`, `%2e%2e`, `C:%5c`, `//`, NUL).
- [x] **2** Cross-site writes are refused: `test_a_cross_site_write_is_refused_and_changes_nothing` (text/plain, foreign Origin, `Sec-Fetch-Site: cross-site`).
- [x] **3** Bad or oversized requests are refused: `test_a_body_over_16_kb_gives_413…`, `test_a_bad_content_length_gives_400`, `test_a_json_body_on_a_read_is_ignored`.
- [x] **4** Only its own names are answered: `test_a_read_addressed_to_a_foreign_host_is_refused`, `test_the_printed_wifi_address_is_answered_too`.
- [x] **5** Security headers and CSP: `test_every_response_has_the_security_headers`. The console showed no CSP violations on any screen.
- [x] **6** Dark luxe look, Lucide icons and no emoji in the interface: checked by eye on every screen; screenshots `08-*`.
- [x] **7** Gem and icon per Habit: checked on Today, Habits, detail and the Look picker.
- [x] **8** Contrast ≥4.5:1: the script found no text under 4.5:1 on any screen or dialog. Text on gradients (primary buttons, done cells) uses dark ink and was checked by eye.
- [x] **9** Calm motion, done-glow and bloom, reduced motion respected: checked by eye. The shimmer is the only infinite animation, it runs only while loading, and it stops under reduced motion.
- [x] **10** Skeletons on first load, in-place patches afterwards: checked by eye (checking in, logging and backfilling patch without replaying anything).
- [x] **11** Dark install:
  - manifest and theme colour `#0B0B10`, `black-translucent` status bar, `color-scheme` dark
  - a new gem icon (`08-app-icon-512.png`)
  - tests: `test_a_home_screen_install_is_dark_from_launch`, `test_each_png_icon_is_the_size_it_claims`
  - not checked on a real phone install (see notes)
- [x] **12** Hero date and multi-ring "3 of 8": `08-today-*`.
- [x] **13** Cards: the 40-character name wraps to 2 lines and no control moves off screen at 375 or 430 (no overflow). The Streak is hidden at 0 and the mini ring shows. **Fixed:** the Habits list's `.habit-link` CSS was leaking onto Today's cards (76px-tall links, indented names). The list's class is now `.habit-row-link`.
- [x] **14** One obvious control per card: checking in Floss and logging 5 km on Run through the number pad both worked.
- [x] **15** Card `⋯` menu (Log entry, View entries, Edit, Archive, Delete…): `08-card-menu-*`.
- [x] **16** Tapping a card body opens the Habit's detail.
- [x] **17** "Not due today" uses a label and a badge, and the text stays at full contrast: `08-today-end-*`.
- [x] **18** Empty state with an Add button, and the one-time hint: `08-empty-today-375`. **Fixed:** the hint's close button is now 44px.
- [x] **19** The floating + appears on Today and Habits and opens Add: `08-add-dialog-*`.
- [x] **20** Detail:
  - back arrow and `#/habit/<id>`; stats, heatmap, today's progress
  - **fixed:** a Weekly target is now rated as "Target met 3 of 4 weeks" instead of a misleading day rate (`08-detail-weekly-rate-*`)
- [x] **21** Entries with remove and Undo. **Fixed:** Undo now restores the Entry on its own Day and time (07:40 stayed 07:40) through DELETE's `restore` body. Tests: `test_undoing_a_removal_restores…`, `…backfilled_entry_keeps_it_without_a_time`.
- [x] **22** The Manage section and the header `⋯` menu: `08-detail-manage-*`.
- [x] **23** Delete: one full-screen confirm, typed name, "Archive instead" as the main button. Journal was deleted for real through the Habits row `⋯`. The keyboard-open layout was checked in ticket 05 (`05-delete-confirm-short-viewport.png`) and is unchanged.
- [x] **24** Habits list:
  - Active and Archived sections; each row has a chevron and `⋯`, and archived rows have an inline Restore
  - Journal was restored this way
  - `08-habits-*`
- [x] **25** Tapping a row opens its detail.
- [x] **26** Add and Edit dialogs:
  - sticky footer, segmented Schedule, "Measure it?" toggle, Look row
  - "Drink water", 8 glasses, was added this way
  - `08-edit-dialog-*`, `08-add-dialog-*`
- [x] **27** Errors show under their field. Renaming Gym to "push/pull DAY" showed "A Habit named Push/pull day already exists." under Name.
- [x] **28** The live preview stays quiet while typing: `test_invalid_input_answers_200…`.
- [x] **29** Automatic looks come from the name, CLI-made Habits included: `test_web_looks.py`. In the seeded data, Read got a book and Run footprints.
- [x] **30** Month heatmap with shapes and a legend: `08-insights-*`. **Fixed:**
  - Day tiles were 40px wide at 375; a `::before` now widens their targets to 44px
  - with no Habits the screen offered "Tap a Day to fill in"; it now offers an Add button (`08-empty-insights-375`)
- [x] **31** Day view with the amber "Editing Sat 5 Dec · Back to today" banner. A Meditate Check-in was backfilled and the toast read "Meditate done · Sat 5 Dec": `08-day-view-*`.
- [x] **32** Toasts:
  - one at a time, Undo for 10s, paused on touch or focus, app wording
  - **fixed:** a toast raised while a dialog was open was inert and hidden under it, so Undo in the Entries sheet could not be reached
  - the toast now moves into the top dialog, and back to the page when the dialog closes
  - `08-entries-undo-over-sheet-*`, `08-entries-restored-*`
- [x] **33** Accessibility:
  - native `<dialog>`s; only the top one closes on Escape; focus returns to the opener (checked after the Entries sheet)
  - a white 2px focus ring
  - no target under 44px except the detail heatmap cells (see notes)

**Every action within 2 taps of where you'd look.**

| Action | Taps |
|---|---|
| Check in | 1 (card ○) |
| Log | 1 (card +) |
| View or remove entries | 1 (progress chip) or 2 (`⋯` → View entries) |
| Edit, rename, Archive, Delete | 2 from Today (`⋯` → item), the Habits list (`⋯` → item) or detail (Manage → item) |
| Restore | 1 (inline pill) |
| Backfill | 2 (Insights → Day → ○) |
| Add | 1 (+) |

**Console.** No JavaScript errors and no CSP violations on any screen, with either database. The only console lines are the browser's own network notes for answers that are refused on purpose: a 400 for a taken name, and a 404 for `#/habit/99`.

**Audit checklist (`audit.md`).**
- **P0/P1:** all resolved.
  - UX §1.1–1.9: card overflow, `⋯` menus, detail screen, Manage, Restore pill, the coach hint, Entries in detail, a single delete confirm, sticky Save, the short form.
  - Visual §2.1–2.5: Lucide, Plus Jakarta Sans, dark tokens, glass cards, the ring hero.
  - Accessibility §3.1–3.6.
  - Bugs §4.1–4.4.
  - Security §5.1–5.3: tests as listed above.
- **P2:** all resolved.
  - §1.10–1.14: Insights opens on the month, the sticky strip, the amber banner, a single toast and a 10s Undo, wording, name-based looks.
  - §2.6–2.12: mini rings, 3 weights, sentence-case form labels, a 4-point scale, glow elevation, the bloom with sound off, no entrance replay.
  - §3.7–3.11.
  - §4.5–4.10: celebrate on the reply, HEAD, describe answers 200, in-place refresh, one look function, `static/**/*`.
  - §5.4–5.5.
- **P3:** §2.14 is now done (the dark manifest and icon).

**Decisions and notes.**
- **Weekly rate:** a Weekly target's rate covers the last 4 Weeks, judged by the Streak's rules. This Week counts only once its target is met. A short Week that was partly Archived, or partly before the Habit was created, is left out.
- **Summary renamed:** `GET /api/month` now answers `totals` instead of `summary`. The Habits list's `habits-summary` class is now `habits-count`.
- **Theme colour:** `--bg` moved from `#0A0A0F` to `#0B0B10`, so the launch screen and the page match exactly.
- **Heatmap cells:** the 12-week heatmap's cells stay 28px, because 12 columns can't reach 44px at 375. That meets WCAG 2.2 AA target size (24px), and the day stepper under "Today" offers the same navigation with 44px buttons.
- **Phone install:** not done on a physical phone. It is covered by the manifest and meta tests and by the icon PNGs being checked at their exact sizes.

### Code review fixes (branch `premium-review-fixes`)

A Standards and Spec review of `premium-web` against `web-app` found the following. Everything under "fix" was fixed, with tests first where behaviour changed.

**Changed.**
- **Bad requests refused cleanly (story 3).**
  - A write whose JSON body isn't an object (`[1]`, `"x"`, `5`, `null`) gets 400 from one shared check in `api._read_body`, so `POST /api/entries` no longer crashes.
  - One shared `parse_id` takes ASCII digits only (so `١` or `１` is no id) and stops at SQLite's int64 range. A Habit id past that is a 404. An Entry id past it is "That Entry was already removed." (400), the same as any unknown Entry, so `DELETE /api/entries/<id>` answers one way for every missing Entry.
- **Records by id.**
  - Check-in, uncheck and Entries take `habit_id` (`GET /api/entries?habit_id=`). Names no longer say which Habit a record is for: one sent as `habit` gets 400 "Say which Habit: send its habit_id.", and an unknown id gets 404.
  - An Entry's Undo payload carries `habit_id`, so a rename between removing it and Undo doesn't lose it.
  - A record refused for an Archived Habit answers `archived_habit_id`, and the error toast's Restore uses `/api/habits/<id>/restore`. The JS sends the id each card already carries, and cards are matched by `data-habit-id`.
- **Spec updated.** Story 20 now says a Weekly target's rate is Weeks met out of the last 4: a Weekly target isn't due on particular Days, so a per-Day rate would mean nothing. Story 33 names the heatmap's ~29px cells as the one exception to 44×44 (WCAG 2.2 AA asks for 24px).
- **Emoji-picker leftovers gone.** `GET /api/looks` dropped `colours`, `emoji_groups`, `suggested` and the schedules' emoji `icon`, along with `PICKER_EMOJIS`, `SUGGESTIONS`, `SCHEDULE_ICONS` and `suggested_emojis`. `emoji` and `chosen_emoji` stay on rows because `ui.js` and `habit-form.js` still read them for looks chosen before icons.
- **Glossary wording.**
  - `recent_completion` is now `recent_done`, and the stats key `completion` is now `done_rate`.
  - The card menu's "Log entry" is now "Add entry", and the detail screen's "Log pages" is now "Add pages". The README says "record an Entry". The CLI's `habit log` stays.
- **Smells.**
  - One `_week_met` judges a Week for the current Streak, the best Streak and `recent_weeks_met`.
  - `Tally(hit, out_of)` replaces the `(done, due)` and `(met, counted)` tuples.
  - One `DayStatus` StrEnum serves `day_status`, `STATUS_WORDS` and the Insights month's shapes, with the same JSON values.
  - `KeywordLook` is a NamedTuple rather than a tuple read by index.
  - `Tracker.entry` (the Entry, its Habit and its Unit that Day) replaces the route's storage chain.
  - `is_write` no longer checks HEAD.
  - A looks-only edit is found by comparing the name and settings before and after, not by matching the message's text.

**Kept, as they are.**
- `wording.py` re-parses domain messages with regexes. Tests pin each pattern, and a structural domain result would change the CLI's internals, which is out of scope.
- `(request, environ, hosts)` travel together in `api.py`, but only through three small private functions.
- The new read-only domain queries (`best_streak`, `day_status`, ...) add no rule and follow ADR 0001.
- "Insights", `perfect_days` and `tracked_days` are app presentation terms, not domain terms, so they stay out of the glossary.

**Checked.** `python -m pytest` is green. A browser smoke test ran against a temporary database on port 8891: check in and uncheck from Today and from the detail screen, record an Entry and Undo it, archive then Restore from the error toast, and open Insights and Habit detail. It showed no console errors besides the deliberate 400 for the refused record.

- Closed: merged into `premium-web` at f8faf8d; code-review fixes merged at 8ed1ff9 (409 tests pass).
