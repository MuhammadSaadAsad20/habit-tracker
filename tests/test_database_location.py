from datetime import datetime

from habit_tracker.cli import main

NOW = datetime(2027, 1, 4, 9, 0)


def test_database_path_comes_from_environment_variable(tmp_path, monkeypatch, capsys):
    db = tmp_path / "from-env.db"
    monkeypatch.setenv("HABIT_TRACKER_DB", str(db))

    main(["add", "Floss"], now=NOW)
    capsys.readouterr()
    main(["report"], now=NOW)

    assert db.exists()
    assert "Floss" in capsys.readouterr().out


def test_database_defaults_to_a_file_in_the_home_directory(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("HABIT_TRACKER_DB", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))

    main(["add", "Floss"], now=NOW)

    assert (tmp_path / ".habit-tracker.db").exists()
