# Agent instructions

India Over Time is a public dashboard of official statistics about India. Readers rely on its numbers, so a wrong figure is worse than a missing feature. These rules apply to every coding agent. People should start with [CONTRIBUTING.md](CONTRIBUTING.md).

## Rules for data

- Never invent, estimate, round differently or fill in a published value. Leave a gap and say why it is there.
- Take values from the official publisher and keep the source, period, unit and access date with them.
- Do not overwrite a published value silently. List the old value, the new value and the source in the pull request.
- Do not join series that have different base years, survey designs or boundaries, unless the publisher provides the link.
- Compute in Python and display the result in the frontend. Do not add statistical calculations to React components.
- Describe what a number shows. Do not credit or blame a government, party or person for it.

## Ask the maintainer first

- Merging a pull request or pushing to `main`. Both publish the live site.
- Changing a published value, a finding or a comparison rule.
- Committing data from a new publisher, or any raw publisher file.
- Publishing issues, comments or releases on GitHub.
- Changing GitHub, Vercel or domain settings.
- Adding a runtime dependency.

## Where things are

| Path | Contents |
| --- | --- |
| `frontend/src/App.jsx` | All pages and their layout |
| `frontend/src/*Model.js` | Turns prepared data into what each page shows |
| `frontend/src/Chart.jsx` | Charts, using ECharts |
| `frontend/src/content/public.js` | Page text. It also holds headline values typed by hand (see below) |
| `frontend/src/data/` | Prepared data. Generated, so never edit it by hand |
| `pipeline/`, `analysis/` | Source adapters and comparisons |
| `pipeline/schedule.toml` | When each series is updated, and the period the site holds |
| `tests/`, `frontend/tests/` | Python and browser tests |

Read the [architecture guide](docs/ARCHITECTURE.md) before changing how data moves, and check [past decisions](docs/decisions/README.md) before reversing one.

## Known traps

- Headline cards in `public.js` (`LEVEL_CARDS` and `FINANCE_RECORDS`) hold typed values and dates. Refreshing `dashboard.json` does not change them, so check both.
- `dashboard.json` and `worldSeries.json` are about 4 MB each, on a single line. Query them with a script instead of printing them.
- After refreshing a series, or adding one, update `pipeline/schedule.toml` and run `python3 -m pipeline.schedule --write-docs`. The tests fail if the schedule and the data disagree.
- This repository cannot regenerate `dashboard.json` yet. Part of the pipeline is maintained separately.
- The hidden RBI page is not linked from the navigation, so the browser tests do not open it.

## How to work

1. Read the issue and its "done when" list. If `ISSUES.local.md` exists, it is the maintainer's private list of planned work: update its status as you go, but never commit it or quote it in public.
2. Create a branch from an up-to-date `main`. Follow the branch and commit formats in [CONTRIBUTING.md](CONTRIBUTING.md#from-idea-to-live-site).
3. Make the smallest change that solves the problem. Leave unrelated code alone and mention what you noticed.
4. Add a test when you fix a bug or add behaviour.
5. Run the [checks](docs/SETUP.md#run-the-checks). For visible changes, also look at the page at phone and desktop widths.
6. Open a pull request. Report what you ran and what you did not or could not check.

Update the docs in the same pull request when a command, path or rule changes. Keep credentials, raw publisher files and personal details out of code, commits, issues and logs.
