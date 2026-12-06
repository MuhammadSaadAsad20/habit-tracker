# habit-tracker

A tiny command-line habit tracker in Python. It exists to practise the
mattpocock-skills flow, so keep features small and build them test-first.

- Code lives in `src/habit_tracker/`, tests in `tests/`.
- Run tests with `python -m pytest`. Every change keeps them green.
- Standard library only unless a ticket says otherwise.

## Agent skills

### Issue tracker

Issues live as local markdown files under `.scratch/<feature>/`. See `docs/agents/issue-tracker.md`.

### Triage labels

Default vocabulary: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.
