from habit_tracker.cli import main


def test_main_shows_help(capsys):
    code = main(["--help"])

    assert code == 0
    assert "habit" in capsys.readouterr().out
