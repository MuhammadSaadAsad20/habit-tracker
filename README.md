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

habit log Read 15                        # log an amount for a measured habit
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

The code is in three files: `cli.py` (commands and output), `domain.py` (the
rules for due, done and streaks) and `storage.py` (SQLite).
