"""Seed a throwaway database with ~14 weeks of believable history for the promo captures."""

import random
import sys
from datetime import date, time, timedelta
from pathlib import Path

from habit_tracker.domain import Tracker
from habit_tracker.storage import Storage

db = Path(sys.argv[1])
db.unlink(missing_ok=True)
storage = Storage(db)
t = Tracker(storage)
rng = random.Random(7)

TODAY = date(2026, 12, 8)  # a Tuesday
START = date(2026, 9, 1)

t.add_habit("Meditate", START)
t.add_habit("Read", START, unit="pages", daily_goal=20)
t.add_habit("Run", START, weekly_target=3)
t.add_habit("Drink water", START, unit="glasses", daily_goal=8)
t.add_habit("Gym", START, weekdays={0, 2, 4})
t.add_habit("Journal", START)

day = START
while day < TODAY:
    recent = (TODAY - day).days
    if recent <= 23 or rng.random() < 0.82:
        t.check_in("Meditate", day, TODAY)
    if recent <= 9 or rng.random() < 0.78:
        t.record_entry("Read", rng.choice([12, 15, 20, 22, 25, 30]), day, time(21, 30), TODAY)
        if rng.random() < 0.5:
            t.record_entry("Read", rng.choice([8, 10]), day, time(7, 40), TODAY)
    if day.weekday() in (1, 3, 5) and rng.random() < 0.9 or (day.weekday() == 6 and rng.random() < 0.3):
        t.check_in("Run", day, TODAY)
    if rng.random() < 0.8:
        t.record_entry("Drink water", rng.choice([8, 8, 9, 10]), day, time(20, 0), TODAY)
    else:
        t.record_entry("Drink water", rng.choice([4, 5, 6]), day, time(20, 0), TODAY)
    if day.weekday() in (0, 2, 4) and (recent <= 14 or rng.random() < 0.85):
        t.check_in("Gym", day, TODAY)
    if recent <= 5 or rng.random() < 0.7:
        t.check_in("Journal", day, TODAY)
    day += timedelta(days=1)

# Today, mid-morning: some done, some left for the film to finish.
t.check_in("Meditate", TODAY, TODAY)
t.record_entry("Read", 12, TODAY, time(7, 45), TODAY)
t.record_entry("Drink water", 5, TODAY, time(11, 0), TODAY)
storage.close()
print("seeded", db)
