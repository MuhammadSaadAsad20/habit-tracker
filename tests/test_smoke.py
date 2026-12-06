from habit_tracker.cli import main


def test_main_runs(capsys):
    main()
    assert "habit-tracker" in capsys.readouterr().out
