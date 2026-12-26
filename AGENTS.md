# Agent instructions

India Over Time is a public dashboard of official statistics about India. Readers rely on its numbers, so a wrong figure is worse than a missing feature. These rules apply to every coding agent. People should start with [CONTRIBUTING.md](CONTRIBUTING.md).

## Rules for data

- Never invent, estimate, round differently or fill in a published value. Leave a gap and say why it is there.
- Take values from the official publisher and keep the source, period, unit and access date with them.
- Do not overwrite a published value silently. List the old value, the new value and the source in the pull request.
- Do not join series that have different base years, survey designs or boundaries, unless the publisher provides the link.
- Compute in Python and display the result in the frontend. Do not add statistical calculations to React components.
- Show and mark forecasts, but never use them in a finding, comparison or label.
- Describe what a number shows. Do not credit or blame a government, party or person for it.

## Ask the maintainer first

- Merging a pull request or pushing to `main`. Both publish the live site. Never bypass branch protection without the maintainer's yes.
- Changing a published value, a finding or a comparison rule.
- Committing data from a new publisher, or any raw publisher file.
- Publishing issues, comments or releases on GitHub.
- Changing GitHub, Vercel or domain settings.
- Adding a runtime dependency.

## Where things are

| Path | Contents |
| --- | --- |
| `frontend/src/routes.js` | The address and menu label of each page |
| `frontend/src/pages/` | One file per page. `layout.jsx` holds the menu and page frame |
| `frontend/scripts/export_overview.py` | The dashboard topics and measures: wording, unit, series and change |
| `frontend/scripts/questions.py` | The question each measure answers, and its answer in plain words |
| `frontend/scripts/state_measures.py`, `export_states.py` | The questions on the state pages, and their figures |
| `frontend/scripts/world_measures.py`, `fetch_world.py` | The questions on the World page, and the download of their figures |
| `frontend/scripts/export_pages.py`, `study_chapters.py` | The figures on measure pages and study chapters |
| `frontend/scripts/pageHeads.js` | Each page's title, description and link preview, and the sitemap |
| `frontend/src/*Model.js` | Turns prepared data into what each page shows |
| `frontend/src/Chart.jsx` | Charts, using ECharts |
| `frontend/src/ShareRow.jsx`, `downloads.js` | The Share and download buttons, and the CSV files they offer |
| `frontend/src/headlines.js` | Picks the figures on the "India today" cards from the data |
| `frontend/src/content/` | Page text: `measures.js`, `study.js`, `method.js`, and `public.js` for the other pages |
| `frontend/src/i18n.jsx`, `frontend/src/locales/` | The languages, and the translation of each English text |
| `frontend/src/data/` | Prepared data. Generated, so never edit it by hand |
| `pipeline/sources/` | One adapter per source |
| `pipeline/update.py` | Refreshes series and reports what changed |
| `analysis/` | Findings, their rules and the comparisons |
| `data/` | Cleaned tables and calculated results. Generated, so never edit it by hand |
| `docs/DATA_SOURCES.md` | Publishers, their reuse terms and how to add one |
| `docs/MAINTAINING.md` | Updating the data, publishing and undoing |
| `pipeline/schedule.toml` | When each series is updated, and the period the site holds |
| `tests/`, `frontend/tests/` | Python and browser tests |

Read the [architecture guide](docs/ARCHITECTURE.md) before changing how data moves, and its [decisions](docs/ARCHITECTURE.md#decisions) before reversing one.

## Known traps

- Some explanations in `frontend/src/content/`, `todayModel.js` and `sinceModel.js` contain figures or patterns that a refresh does not change. Read them when you update a series.
- `dashboard.json` is about 5 MB and the files in `data/world` can be 250 KB, each on a single line. Query them with a script instead of printing them.
- `pipeline.update` updates the schedule for monthly releases. For any other series, update `pipeline/schedule.toml`. The tests fail if the schedule and the data disagree.
- Reserve Bank of India tables come only from files the maintainer supplies. Do not download them by script.
- Changing an English text drops its translations. Run `node frontend/scripts/translations.js` to see which languages need it again.
- The hidden RBI page is not linked from the navigation, so the browser tests do not open it.

## Commands

```sh
npm --prefix frontend ci              # install
npm --prefix frontend run dev         # run the site
npm --prefix frontend run lint
npm --prefix frontend run build
npm --prefix frontend test            # card and browser tests, so build first
.venv/bin/python -m pipeline.schedule # show what is overdue
.venv/bin/python -m pipeline.update --due
.venv/bin/python -m ruff check .
.venv/bin/python -m unittest discover -s tests
```

[Contributing](CONTRIBUTING.md#set-up) explains how to create `.venv`.

## Code and comments

- Match the style of the code around the change.
- Prefer clear names to comments. Most code needs no comment.
- Comment only on what a developer cannot see in the code: a reason, a limit, or a quirk of a source. Keep it to one or two lines.
- Write for a developer reading the file for the first time. Leave out the history of the change, dates, conversations, prompts and tools.
- Refer only to files that are in this repository.
- Do not add divider comments or leave code commented out.
- Apply the same rules to docstrings, commit messages and pull requests.

## Code Review Rules

Flag these in a review:

- **Missing values shown as zero.** `Number(null)` is 0. Keep the value missing and leave a gap in the chart.
- **Published values that changed without being listed.** The pull request must show the old value, new value and source.
- **Series joined across a change of base year, survey or boundary.** Keep them separate, unless the publisher provides the link.
- **Statistics calculated in React.** Move them to Python.
- **Text that credits or blames someone for a number.** Describe the number instead.
- **Credentials, raw publisher files or personal details.** They must not be committed.

Leave formatting and lint to the automated checks.

## How to work

1. Read the issue and its "done when" list. If `ISSUES.local.md` exists, it is the maintainer's private list of planned work: update its status as you go, but never commit it or quote it in public.
2. Create a branch from an up-to-date `main`. Follow the branch and commit formats in [CONTRIBUTING.md](CONTRIBUTING.md#make-a-change).
3. Make the smallest change that solves the problem. Leave unrelated code alone and mention what you noticed.
4. Add a test when you fix a bug or add behaviour.
5. Run the lint, build and tests above. For visible changes, also look at the page at phone and desktop widths.
6. Open a pull request. Report what you ran, what you did not or could not check, and which AI tool you are.

Update the docs in the same pull request when a command, path or rule changes. Keep credentials, raw publisher files and personal details out of code, commits, issues and logs.
