# 01: A web server and a colourful, read-only Today tab

**What to build:** `habit-web` (or `python -m habit_tracker.web`) starts a standard-library server on the PC, prints the address for this PC and for a phone on the same Wi-Fi, and serves a mobile-first single-page app. The Today tab shows today's **Daily Report** as bright, rounded cards (one colour and emoji per **Habit**, defaulted from a palette by the **Habit**'s id), with the date header, a "3/5 done" counter, each card's progress text and 🔥 **Streak** exactly as the CLI words them, a faded "Not due today" section, a friendly empty state, and a bottom tab bar (Today, Habits, History; the other two can say "coming soon" for now). It reloads when the page becomes visible again. It can be added to a phone's home screen (manifest, icon, meta tags). Read-only: no recording yet.

Lay the code out so later tickets can each add their part with little overlap: API routes grouped by feature (report, check-ins, entries, habits) and the JavaScript and CSS split per tab plus a shared `ui` piece (toasts, sheets, number pad later), so tickets 02, 03 and 04 can be built in parallel.

Spec: `.scratch/habit-tracker-web-app/spec.md` (stories 1-7, 10, 12-15, 5, 30; Implementation and Testing Decisions)

**Blocked by:** None (can start immediately)

**Status:** done

- [x] `habit-web` is a project script; `python -m habit_tracker.web` starts the server; `--port` (default 8765) and `--local` work; the start-up output shows the PC and Wi-Fi addresses and the network warning
- [x] The server uses the same database location as the CLI, honouring `HABIT_TRACKER_DB`
- [x] API tests (WSGI app called directly, fixed clock, temporary database): report heading, due and not-due rows, done count, progress and **Streak** text matching the CLI's, empty state, **Archived** hidden, a met **Weekly target** under not due, default colour and emoji per **Habit**
- [x] API tests: a **Check-in** made through the CLI appears in the next report; moving the clock past midnight changes the report
- [x] A test shows `/` serves the page and every file it references is served with the right content type; unknown paths give 404
- [x] Checked by hand at phone size in a browser, with a screenshot in this ticket's comments
- [x] All existing tests still pass

## Comments

Built test-first in 156fd93 and 0217816, merged in 31d01fd. Stdlib WSGI server in `habit_tracker/web/`, routes per feature, JS/CSS per tab. Hand check at 390x844: screenshot `screenshots/01-today.png`. Code review fixes merged in c07c75e. Integration branch `web-app`, 268 tests green.
