# Spec: habit-tracker web app v1

Status: ready-for-agent

## Problem Statement

The `habit-app` window works but it is dull, grey and desktop-only, and it only covers today's routine: anything else (editing, **Archiving**, deleting, past **Days**, fixing **Entries**) still means typing `habit` commands. I want something that feels like a phone app: colourful, friendly, big tap targets, and with every feature the CLI has, that I can open on my phone while my data stays on my PC.

## Solution

A small web server, started with `habit-web`, that runs on my PC using only Python's standard library and serves a single-page, mobile-first web app. I open the address it prints in my phone's browser on the same Wi-Fi (or on the PC itself) and can add it to my home screen. It reads and writes the same database as `habit` and `habit-app`, so all three always agree.

The look is **bright and playful**: a light background, each **Habit** shown as a rounded card in its own bright colour with its own emoji, a big tap-to-complete button, progress bars for measured **Habits**, a 🔥 **Streak** badge, a "3/5 done" counter at the top, and confetti when every due **Habit** is **Done**. A bottom tab bar switches between **Today**, **Habits** and **History**.

Every CLI feature is reachable: the **Daily Report**, **Check-ins** and unchecking, recording and removing **Entries**, adding and editing **Habits** (including renaming and changing **Schedule**, **Unit** and **Daily goal**), **Archiving**, restoring, deleting, and viewing or backfilling past **Days**.

The desktop window app and the CLI stay as they are.

## User Stories

### Starting it

1. As a user, I want to start the web app with a `habit-web` command, or `python -m habit_tracker.web` when the Scripts folder isn't on my PATH, so that I start it like the other tools.
2. As a user, I want the server to print the address to open on this PC and the address to open on my phone (my PC's Wi-Fi IP and the port), so that I don't have to work out my IP.
3. As a user, I want `--port` to pick the port (default 8765) and `--local` to only allow this PC, so that I can choose whether my phone can reach it.
4. As a user, I want it to use the same database as the CLI, honouring `HABIT_TRACKER_DB`, so that my **Habits** are the same everywhere.
5. As a phone user, I want to add the app to my home screen and have it open full-screen with its own name and icon, so that it feels like an app.

### Today tab

6. As a user, I want a header with today's date (for example "Sunday 6 Dec") and a counter of how many due **Habits** are **Done** ("3/5 done"), so that I see my day at a glance.
7. As a user, I want each due **Habit** as a colourful card showing its emoji, name, **Streak** with a 🔥 (days, or weeks for a **Weekly target**), and its progress text exactly as the CLI words it ("15/20 pages", "1/3 this week"), so that the app and CLI agree.
8. As a user, I want an unmeasured card to have a big round button I tap to record a **Check-in** and tap again to remove it, so that completing a **Habit** is one tap.
9. As a user, I want a measured card to show a progress bar towards its **Daily goal** and a **+** button that opens a number pad to record an **Entry**, so that I can log pages or km quickly.
10. As a user, I want a **Done** card to look clearly finished (filled colour, check mark), so that I can see what's left.
11. As a user, I want confetti and a short cheer when the last due **Habit** becomes **Done**, so that finishing my day feels rewarding.
12. As a user, I want **Habits** not due today in a faded "Not due today" section, with a met **Weekly target** there too, exactly as in the CLI's report, so that the two never disagree.
13. As a user, I want **Archived** **Habits** left out of the Today tab, so that set-aside **Habits** don't clutter it.
14. As a new user with no **Habits**, I want a friendly empty state with a button to add my first **Habit**, so that I know where to start.
15. As a user, I want the Today tab to reload when I come back to the app (tab becomes visible) and to move to the new **Day** after midnight, so that I never record onto yesterday by mistake.

### Entries

16. As a user, after recording an **Entry** I want a toast naming what was recorded with an **Undo** button that removes it, so that I can fix a typo without the terminal.
17. As a user, I want to tap a measured card's progress to see that **Day**'s **Entries** with their times and remove any of them, so that I can fix mistakes later.
18. As a user, I want an amount that isn't a number greater than zero refused with the CLI's message, so that bad data never gets in.

### Habits tab

19. As a user, I want a list of all my **Habits**, each with its colour, emoji and a plain description of its **Schedule**, **Unit** and **Daily goal** (worded as `habit list` words them), with **Archived** ones in their own section, so that I can see how everything is set up.
20. As a user, I want an "Add habit" button opening a sheet with: name, emoji picker, colour picker, **Schedule** (*Every day*, *On these weekdays* with seven day chips, or *N days a week* with a 1–7 stepper), optional **Unit** and optional **Daily goal** (enabled only with a **Unit**), so that I can set up any **Habit** the CLI can.
21. As a user, I want to tap a **Habit** to edit it: rename it, change its emoji and colour, change its **Schedule**, **Unit** or **Daily goal** (taking effect from today, as in the CLI), or remove its **Unit** or **Daily goal**, so that I never need `habit edit`.
22. As a user, I want to **Archive** a **Habit** and restore it again from the same screen, so that I can set **Habits** aside.
23. As a user, I want to delete a **Habit** only after typing its name to confirm, with a clear warning that its history goes for good, so that I can't delete by accident.
24. As a user, I want invalid input (empty or duplicate name, no weekdays picked, a target outside 1 to 7, a goal of zero or less) refused with the domain's message next to the form, so that the app and CLI behave the same.
25. As a user, I want a new **Habit** to get a colour and emoji automatically if I don't pick them, so that adding is quick.

### History tab

26. As a user, I want to pick a past **Day** (a week strip with arrows, plus a date picker), so that I can look back.
27. As a user, I want to see that **Day**'s **Daily Report** with the same cards as Today, so that I see what I did.
28. As a user, I want to record or remove **Check-ins** and record **Entries** on a past **Day**, with the same rules as the CLI (not before the **Habit** was created, not in the future, not while **Archived**), so that I can backfill.
29. As a user, I want the week strip to show a small dot per **Day** coloured by how much was **Done**, so that I can spot gaps.

### Messages

30. As a user, I want successes shown as a short toast at the bottom and errors in red, worded as the domain words them, so that I always know what happened.
31. As a user, I want messages that mention CLI commands (such as "Restore it with: habit restore Read") replaced in the app by wording and buttons that fit the app, so that I'm not told to type commands on my phone.

## Implementation Decisions

- **Standard library only.** The server is `wsgiref.simple_server` serving a WSGI app; the page is plain HTML, CSS and vanilla JavaScript shipped inside the package (`habit_tracker/web/static/`). No build step, no npm, no frameworks. Fonts are system fonts.
- **Package layout:** `habit_tracker/web/` holds `__main__.py` (start-up, address printing, `--port`, `--local`), an `api.py` WSGI app that serves the static files and a JSON API, and `static/` (`index.html`, `css/` and `js/` with a shared file or two plus one per tab, `manifest.webmanifest`, SVG/PNG icons in `icons/`). `habit-web` is a `[project.scripts]` entry. The static files are package data.
- **JSON API over the existing Tracker.** Each request opens `Storage` on the database path, builds a `Tracker`, does one thing and closes it, as the window's view model does. The API is built from a database path and a clock (callable returning now), so tests use a fixed clock and a temporary database. Endpoints (shape, not final names): `GET /api/report?day=` (heading, due rows, not-due rows, done count, empty flag), `POST /api/checkin`, `POST /api/uncheck`, `POST /api/entries`, `GET /api/entries?habit=&day=`, `DELETE /api/entries/<id>`, `GET /api/habits`, `POST /api/habits`, `PATCH /api/habits/<name>`, `POST /api/habits/<name>/archive`, `POST /api/habits/<name>/restore`, `DELETE /api/habits/<name>` (body carries the typed confirmation). Errors return 400 with `{"error": message}`, where message is the `HabitError` text.
- **Reuse, don't duplicate.** Progress and **Streak** text come from `report_text.py`, **Schedule** choices and descriptions from `schedule.py`, the database path from `storage.default_db_path()`, as the CLI and window already do. The report rows can reuse or share code with `view_model.py`.
- **Habit looks are a new, app-only setting.** A new `habit_looks` table (`habit_id` → `colour`, `emoji`, cascading on delete) added with `CREATE TABLE IF NOT EXISTS`, so existing databases upgrade in place and the CLI ignores it. A **Habit** without a row gets a colour and emoji picked from a fixed palette by its id, so CLI-made **Habits** look good too. Colour and emoji are presentation, not domain: no glossary change.
- **App-friendly wording.** Domain messages are shown verbatim except those that point at CLI commands; the API (not the JavaScript) rewrites or replaces those, e.g. archiving answers "Archived Read." and the app offers a Restore button.
- **Phone friendly.** Mobile-first layout, max content width ~480px centred on a PC, tap targets at least 44px, a bottom tab bar, a `viewport` meta tag, the web app manifest and `apple-mobile-web-app-capable` meta for home-screen installs. No service worker (it needs HTTPS off localhost).
- **Network exposure.** By default the server listens on all interfaces so a phone on the same Wi-Fi can reach it, and prints a one-line warning that anyone on that network can use it; `--local` binds to 127.0.0.1. There is no login.
- **Look:** bright and playful: light background, a palette of ~8 saturated card colours with good contrast for white text, rounded 16–20px cards, soft shadows, a bouncy tap animation, a CSS/JS confetti burst (no library) respecting `prefers-reduced-motion`.
- **Desktop window and CLI unchanged.** Their behaviour and output do not change.

## Testing Decisions

- **Good tests check what the user sees and what ends up in the database**, through the JSON API: call the WSGI app directly (a small test helper builds the environ and collects status, headers and JSON body), with a fixed clock and a temporary database. No real sockets, no browser.
- **Built test-first**, red-green-refactor, one behaviour at a time. Each user story with server-side behaviour gets at least one API test, for example: check in then uncheck and see `done` flip; record 12 then 10 against a goal of 20 and see "22/20 pages" and done; undo an Entry by its id; add each **Schedule** choice and see it in `GET /api/habits` described as `habit list` describes it; edit takes effect from today and a past **Day**'s report keeps the old settings; delete refused without the matching name; backfill refused before creation and in the future; a CLI check-in appears in the next report; the clock moving past midnight changes the report; looks default for CLI-made **Habits**; messages naming CLI commands are reworded.
- **Prior art:** the CLI tests drive `main` with a fixed `now` and temporary `db_path`; the window's view model tests do the same. Follow that pattern.
- **Static files:** one test checks `/` serves the page and that every file `index.html` references is served with the right content type.
- **JavaScript is not unit-tested** (no test runner in the standard library). Keep logic in the API so the JS only draws what it is given and sends what the user did. Each UI ticket is checked by hand in a browser at phone size before it is closed, with a screenshot.
- **Regression:** all existing tests keep passing unchanged.

## Out of Scope

- Hosting on the internet, user accounts, logins, HTTPS.
- Offline use, service workers, push notifications and reminders.
- Native app stores or packaged installers.
- Dark mode and theme switching.
- Charts beyond the History week strip.
- Changes to the CLI's or the window app's behaviour or output.

## Further Notes

- Third run of the skills flow in this repo. The glossary and ADR 0001 apply unchanged; the History tab shows past **Days** judged by the settings in force on them.
- `pip install -e .` puts scripts in a folder not on PATH on the author's machine, so story 1's `python -m` route matters.
