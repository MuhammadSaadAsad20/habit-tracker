import io
import shlex
import sys
from datetime import datetime

from habit_tracker.cli import main

MONDAY = datetime(2027, 1, 4, 9, 0)


def run(tmp_path, capsys, command, now=MONDAY, stdin=""):
    """Run one `habit` command at `now`, typing `stdin` if it asks for input."""
    original = sys.stdin
    sys.stdin = io.StringIO(stdin)
    try:
        code = main(shlex.split(command), now=now, db_path=tmp_path / "habits.db")
    finally:
        sys.stdin = original
    captured = capsys.readouterr()
    return code, captured.out, captured.err
