import shlex
from datetime import datetime

from habit_tracker.cli import main

MONDAY = datetime(2027, 1, 4, 9, 0)


def run(tmp_path, capsys, command, now=MONDAY):
    code = main(shlex.split(command), now=now, db_path=tmp_path / "habits.db")
    captured = capsys.readouterr()
    return code, captured.out, captured.err
