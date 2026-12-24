# Blue Journey — Agent Instructions

## Agent skills

### Issue tracker

GitHub Issues in `Nicolas725/blue-journey-utn` (via `gh` CLI). See `docs/agents/issue-tracker.md`.

### Triage labels

Default five-role vocabulary (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context layout (`GLOSSARY.md` and `docs/adr/` at repo root). See `docs/agents/domain.md`.

### Development notes and integration

Read `docs/agents/dev-notes.md` before changing code or running the test suites (links to `AGENT_BOOTSTRAP.md` and `README.md` for setup and test commands).

`dev` is the single integration branch for both code and documentation (`Merge ticket #N: <título>`), reserving `main` strictly for release cuts from `dev`.

## Delivery dates

Decide on merit: weigh scope, options and priorities by quality, the rubric and the design, as if no delivery date existed. Answers carry no talk of urgency, margin or time left.

Dates are facts to state only when the team asks about dates or the schedule (for example, [the schedule ticket](https://github.com/Nicolas725/blue-journey-utn/issues/15)). Even then, a date never justifies cutting scope or changing a design decision. Decisions already taken stay as they are unless the team reopens one.
