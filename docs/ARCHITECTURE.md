# Architecture

| Directory | Contents |
| --- | --- |
| `pipeline/` | One adapter per source, the update schedule and the command that refreshes series |
| `data/` | Cleaned tables, the series catalogue, the rule behind each finding and the results |
| `analysis/` | The findings and comparisons |
| `frontend/` | The React site, its prepared data and the scripts that write that data |
| `tests/`, `frontend/tests/` | Python and browser tests |

## How a number reaches the page

1. An adapter in `pipeline/sources/` downloads the publisher's figures to `data/raw/`, which Git ignores. It writes a clean table to `data/tidy/` and describes the series in `data/catalog.json`.
2. `python -m analysis` recalculates the findings, using the rules in `data/question_registry.json`.
3. The scripts in `frontend/scripts/` write the site's data to `frontend/src/data/`. They also calculate changes and write the answers, so React only displays results.
4. A pull request shows every changed file. The tests rebuild the data and fail if a committed file differs.
5. Merging to `main` makes Vercel build and publish the site.

World figures take a shorter route: `fetch_world.py` downloads them from the World Bank and IMF straight into `frontend/src/data/world/`.

| Page | Data | Written by |
| --- | --- | --- |
| Dashboard | `overview.json` | `export_overview.py`, with the wording in `questions.py` |
| States | `states.json` | `export_states.py`, with the wording in `state_measures.py` |
| World | `world.json`, `world/` | `export_world.py` and `fetch_world.py`, with the wording in `world_measures.py` |
| Measure pages | `measurePages.json` | `export_pages.py` |
| Study | `study.json` | `study_chapters.py`, run by `export_pages.py` |
| Older detailed pages | `dashboard.json` | `export_data.py` |

The longer texts are in `frontend/src/content/`.

The measure, state, world and study pages have a Share button, from `frontend/src/ShareRow.jsx`, and offer their figures as a CSV built by `frontend/src/downloads.js`. Measure and World charts also download as pictures. The CSVs come from the English prepared data, so they are the same in every language. A missing figure stays empty with a note, and runs that cannot be compared are separate series.

## Add a measure

**To the dashboard**

1. Add it to `export_overview.py`. Start a new run wherever the publisher changed the base year, survey or definition.
2. Write its question and answer in `questions.py`, and describe it in `content/measures.js`.
3. Run `export_overview.py`, then `export_pages.py`.

**To the state pages**

1. Write its question and answer in `state_measures.py`. Mark totals, which are not compared between states.
2. Read its figures in `export_states.py`, say why a state can be missing, and run it.

**To the World page**

1. Check that its publisher allows open reuse. Some World Bank indicators belong to others.
2. Add its code to `fetch_world.py` and its question to `world_measures.py`.
3. Run `fetch_world.py` with the code, then `export_world.py`. Leave out figures that cannot be right in `drop_errors()`, and say why.

Compare a few figures with the publisher's own page each time.

## Change a study chapter

Write the words in `content/study.js` and prepare the figures in `study_chapters.py`, then run `export_pages.py`. Each part that states an answer names its finding, such as `G3`. The tests fail if the two disagree. Put a question that cannot be answered fairly in `UNANSWERED`.

## Link previews and search

WhatsApp, X and LinkedIn do not run JavaScript, so a shared link shows only what is in the HTML. When the site is built, `frontend/scripts/pageHeads.js` writes a copy of `index.html` for each page, with its own title, description and preview, and writes `sitemap.xml` and `robots.txt`. It finds the measure pages and study chapters in the data and in `content/study.js`. A new page in the menu needs an entry in its `MAIN_PAGES`, with the label used in `routes.js`, or `frontend/tests/previews.spec.js` fails.

Every link shows the picture in `frontend/public/preview.png`. To change it, edit `frontend/scripts/previewImage.js` and run `node frontend/scripts/previewImage.js`.

## Languages

`frontend/src/locales/<code>.json` lists each English text and its translation. A text without one is shown in English. Figures are filled in afterwards, so a translation must keep the fields, such as `{whole}`, and the bold marks.

- **Correct a translation:** find the English text in the file and change the text beside it.
- **Add text:** wrap it in `t('...')`, or in `<Text of="...">` if it holds a link or bold words. Text in `content/` and the prepared data is found without this.
- **Fill the gaps:** `node frontend/scripts/translations.js` counts what is missing. Save the missing texts with `node frontend/scripts/translations.js hi > new.json`, fill them in, and add them with `node frontend/scripts/translations.js hi new.json`.
- **Add a language:** create its file with `{}` in it, add it to `LANGUAGES` in `i18n.jsx` with a font that has its letters, and fill the gaps.

## Decisions

- **Prepared data is in Git.** Anyone can build the full site from a clone, and every changed number appears in a pull request.
- **A person publishes every update.** The scheduled job only proposes one. It holds back a release if figures disappear or a finding would change.
- **Forecasts are shown but never used in a result.** In IMF series the current year and later count as forecasts. The statistics ministry's advance estimates of yearly GDP are left out.
- **Figures and conclusions are apart.** The dashboard shows figures. Only the study draws conclusions, and it stays a draft until someone outside the project has reviewed it.
- **The dashboard asks everyday questions.** Shares are written as "81 out of 100 people", because that is easier to understand than a percentage. Nothing moves by itself.
- **English is the source text.** A computer writes the first translation, the site says so, and the English text decides if a sentence is unclear.
