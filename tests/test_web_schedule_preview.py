"""The add and edit sheets' live Schedule preview stays quiet while you type: always 200."""

from web_helpers import cli, clock, db_path, web  # noqa: F401  (pytest fixtures)


def _preview(web, body):
    response = web.post("/api/habits/describe", json=body)
    assert response.status == 200
    return response.json


def test_a_valid_form_is_described_with_no_problem(web):
    assert _preview(web, {"schedule": "WEEKLY_TARGET", "weekly_target": 3}) == {
        "description": "Weekly target 3", "problem": None}


def test_invalid_input_answers_200_with_the_problem_worded_as_the_domain_words_it(web):
    assert _preview(web, {"schedule": "ON_THESE_WEEKDAYS", "weekdays": []}) == {
        "description": None, "problem": "Pick at least one day of the week."}
    assert _preview(web, {"schedule": "WEEKLY_TARGET", "weekly_target": 9}) == {
        "description": None, "problem": "A Weekly target must be between 1 and 7."}
    assert _preview(web, {"schedule": "EVERY_DAY", "unit": "pages", "daily_goal": "-1"}) == {
        "description": None, "problem": "A Daily goal must be a number greater than zero."}
    assert _preview(web, {"schedule": "SOMETIMES"})["problem"].startswith("Pick a Schedule")
