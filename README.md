# habit-tracker

A small command-line habit tracker. Add the habits you want to keep, check them
off each day, log amounts for habits you measure, and get a daily report with
your streaks.

```text
$ habit report
Daily Report for 2026-12-06
Due
  [ ] Read  15/20 pages  streak 0 days
  [ ] Run  0/3 this week  streak 0 weeks
  [x] Meditate  streak 1 day
Not due
  Gym
```

Python 3.11+, standard library only. Data is kept in a local SQLite file.

## Try it online

**[muhammadsaadasad20.github.io/habit-tracker](https://muhammadsaadasad20.github.io/habit-tracker/)**:
open it on any phone or computer and start adding habits. Nothing to install,
no account. Share the link with anyone; each person gets their own habits.

On a phone, add it to your home screen (Safari: Share, then *Add to Home
Screen*; Chrome: menu, then *Add to Home screen*) and it opens full screen like
an app.

## Install

```sh
git clone https://github.com/MuhammadSaadAsad20/habit-tracker.git
cd habit-tracker
pip install -e .
```

This installs the `habit` command. If your shell can't find it, run
`python -m habit_tracker.cli` instead.

## Usage

### Add habits

```sh
habit add Meditate                       # due every day
habit add Gym --days mon,wed,fri         # due on chosen weekdays
habit add Run --weekly 3                 # done on any 3 days a week
habit add Read --unit pages --goal 20    # measured, with a daily goal
```

In PowerShell, quote comma lists (`--days "mon,wed,fri"`), or PowerShell
splits them into separate arguments.

### Record what you did

```sh
habit checkin Meditate                   # mark it done today
habit checkin Gym --day 2026-12-04       # or on a past day
habit uncheck Meditate                   # take a check-in back

habit log Read 15                        # record an Entry for a measured habit
habit log Read 10 --time 21:30
habit entries Read                       # list today's entries, with ids
habit unlog 3                            # remove an entry by its id
```

A measured habit counts as done once its entries reach the daily goal, or after
any entry if it has no goal.

### See how you're doing

```sh
habit report                             # today's report
habit report --day 2026-12-04            # any past day
habit list                               # every habit and its settings
```

### Change your habits

```sh
habit edit Gym --days mon,thu            # new schedule from today on
habit edit Read --goal 30
habit edit Read --rename Reading         # keeps its history
habit archive Run                        # set aside, history kept
habit restore Run
habit delete Run                         # permanent; asks you to type the name
```

Edits apply from the day you make them. Past days keep the settings they had at
the time, so old reports and streaks don't change (see
[ADR 0001](docs/adr/0001-habit-settings-take-effect-from-change-day.md)).

Run `habit --help` or `habit <command> --help` for every option.

## The web app (and your phone)

The same habits, on the same database, in a dark, phone-first web app: check
in and log from Today, open a habit for its streaks, 12-week heatmap and
entries, manage everything from the Habits tab, and backfill missed days from
Insights.

```sh
habit-web                                # serve on this PC and your Wi-Fi
python -m habit_tracker.web              # the same, if habit-web isn't on PATH
habit-web --local                        # this PC only (binds 127.0.0.1)
habit-web --port 8080                    # another port (default 8765)
```

It prints two addresses:

```text
Habit tracker web app
  On this PC:  http://localhost:8765
  On your phone (same Wi-Fi):  http://192.168.1.23:8765
```

**On your phone:** join the same Wi-Fi as the PC and open the second address.
To use it like an app, add it to your home screen (Safari: Share, then *Add to
Home Screen*; Chrome: menu, then *Add to Home screen* or *Install app*). It
opens full screen with a dark icon and status bar. If the phone can't connect,
allow Python through the PC's firewall for private networks. The server has to
keep running on the PC while you use it.

Where things are:

- **Today:** tap ○ to check in, or **+** on a measured habit to record an Entry.
  Every card has a **⋯** menu (Add entry, View entries, Edit, Archive, Delete);
  a long press opens it too. Tap a card to open the habit.
- **A habit:** streaks, done rate and a heatmap (tap a day to see it), that
  day's entries with remove and Undo, and a **Manage** section: Edit, Archive
  or Restore, Delete.
- **Habits:** every habit with a **⋯** menu; archived ones have **Restore**.
- **Insights:** a month calendar; tap a past day to fill it in.

### Security

The web app has **no login**. By default it listens on your Wi-Fi so your
phone can reach it, which means anyone on the same network can open it and
change your habits. On a network you don't trust, run `habit-web --local`.

What it does to stay safe on a home network:

- It serves only its own files, from a list made at start-up; any other path
  is a 404, so it can't be used to read other files on the PC.
- It answers only to `localhost`, `127.0.0.1`, `[::1]` and the Wi-Fi address it
  prints, which stops DNS-rebinding tricks.
- Changes must be same-origin JSON (`Content-Type: application/json`), so
  other websites you visit can't change your data.
- Request bodies over 16 KB are refused (413) and malformed ones get a 400.
- Every response carries `X-Content-Type-Options: nosniff`,
  `Referrer-Policy: no-referrer` and a strict Content Security Policy that
  also forbids framing, so the Delete flow can't be clickjacked.

It is plain HTTP and meant for your own network, not the internet.

## The online version

The link above runs the very same Python code, in your browser instead of on a
server. [Pyodide](https://pyodide.org) (Python compiled to WebAssembly) loads
this package and runs the web app's API right there, and your database is kept
in the browser's own storage (IndexedDB).

- **Private:** your habits never leave your device. There is no server
  holding anyone's data, so nobody else (not even the site's owner) can see
  them.
- **Per device and per browser:** the habits on your phone and on your laptop
  are separate, and the online version doesn't share data with `habit` or
  `habit-web` on your PC.
- **Clearing the browser's site data deletes your habits.** The app asks the
  browser to keep its storage, but browsers may still clear it.
- **First visit:** Python downloads once (a few MB from the jsDelivr CDN), so the
  first load takes a few seconds; after that the browser caches it.

It is published by [a GitHub Actions workflow](.github/workflows/pages.yml): every
push to `main` runs the tests, builds the site with `python tools/build_site.py
_site` and deploys it to GitHub Pages. To try a build locally:

```sh
python tools/build_site.py _site/habit-tracker
python -m http.server 8000 --directory _site       # then open http://localhost:8000/habit-tracker/
```

## How streaks work

- **Daily and weekday habits:** the streak counts consecutive due days that
  were done. Days a habit isn't due, and days it was archived, are skipped
  rather than breaking the streak.
- **Weekly targets:** the streak counts consecutive weeks where the target was
  met.

[GLOSSARY.md](GLOSSARY.md) defines each term exactly: Habit, Check-in, Entry,
Done, Streak and the rest.

## Where your data lives

Habits are stored in `~/.habit-tracker.db`. To use a different file, for
example while trying things out, set `HABIT_TRACKER_DB`:

```sh
HABIT_TRACKER_DB=/tmp/test.db habit report         # macOS / Linux
$env:HABIT_TRACKER_DB = "C:\temp\test.db"          # Windows PowerShell
```

## Tests

```sh
python -m pytest
```

## How it was built

This was a practice project for
[Matt Pocock's agent skills](https://www.aihero.dev/skills), built with Claude
Code. It went through the full flow, and the record of each step is in the repo:

1. **Grilling:** an interview that settled what the app should do, producing
   [GLOSSARY.md](GLOSSARY.md) and the [ADRs](docs/adr/).
2. **Spec:** [.scratch/habit-tracker-v1/spec.md](.scratch/habit-tracker-v1/spec.md).
3. **Tickets:** ten thin end-to-end slices in
   [.scratch/habit-tracker-v1/issues/](.scratch/habit-tracker-v1/issues/).
4. **Test-driven implementation:** one commit per ticket, each test written
   before the code that passes it.
5. **Code review and PR:** two rounds of review fixes, then
   [the PR write-up](.scratch/habit-tracker-v1/pr.md).

The core is in three files: `cli.py` (commands and output), `domain.py` (the
rules for due, done and streaks) and `storage.py` (SQLite). The web app is
`web/` (a standard-library WSGI server and JSON API) with its page in
`web/static/` (plain HTML, CSS and JavaScript, no build step); its redesign
went through the same flow in
[.scratch/habit-tracker-premium-web/](.scratch/habit-tracker-premium-web/).
`tools/` holds the scripts that build the icon sprite, the app icons and the
published site (`build_site.py`, with its in-browser loader in `tools/site/`).
