# Architecture and data

| Directory | Contents |
| --- | --- |
| `pipeline/` | One adapter per source, the update schedule and the command that refreshes series. |
| `data/` | Cleaned tables, the series catalogue and the calculated results. |
| `analysis/` | The findings, their rules, the peer benchmarks and the fixed-period comparison. |
| `frontend/` | React interface, data models, ECharts components and the scripts that write the site data. |
| `tests/` | Offline Python checks of the calculations, adapters and prepared data. |
| `frontend/tests/` | Browser tests that open every page of the built site. |

The published interface displays prepared results. Its domain findings and
fixed-period comparisons use independent rules. The frontend keeps reported
series, reference periods, and missing values separate.

## How a number reaches the page

Take India's GDP growth on the World page:

1. The World Bank publishes it through its public API.
2. `frontend/scripts/fetch_world.py` downloads it and writes `frontend/src/data/world/NY.GDP.MKTP.KD.ZG.json`, with the source, unit and date fetched. It leaves out figures that cannot be right, and says why.
3. A pull request shows the changed file. Checks confirm that each measure has a source, a unit and values for India.
4. `frontend/src/worldModel.js` selects the rows for the page, and `WorldChart.jsx` draws them. The page loads only the measure the reader chose.
5. Merging to `main` makes Vercel build and publish the site.

Most Indian series take a longer route, through `dashboard.json`:

1. An adapter in `pipeline/sources/` downloads the publisher's figures to `data/raw/`, which Git ignores.
2. The adapter writes a cleaned table to `data/tidy/` and describes the series in `data/catalog.json`.
3. `python -m analysis` recalculates the [findings](FINDINGS.md) and the fixed-period comparison.
4. `frontend/scripts/export_data.py` combines the tables and results into `dashboard.json`.

IMF series include forecasts, which the site marks and [keeps out of results](decisions/0003-keep-forecasts-out-of-results.md).

The dashboard page reads only `overview.json`, a small file that
`frontend/scripts/export_overview.py` prepares from the two files above. It also
calculates how much each measure changed. `questions.py` turns each figure into a question
and a short answer, such as "81 out of 100 people cook with gas, electricity or another clean
fuel", so an answer changes with its figure. The larger files load when a reader opens a
page that needs them.

Every measure has a page, such as `/measure/infant-deaths`, and the study has a chapter for
each topic, such as `/study/health`. They read `measurePages.json` and `study.json`.
`frontend/scripts/export_pages.py` and `study_chapters.py` prepare both and do their
calculations. The words are in `content/measures.js` and `content/study.js`. A test fails
if an answer in the study no longer matches its finding, so that the text is reviewed.

Each state has a page, such as `/states?state=kerala`, and `/states?show=women-in-work`
colours the map by one measure. Both read `states.json`, which
`frontend/scripts/export_states.py` prepares from the tables in `data/tidy`.

The address of the World page holds the measure and the added countries, such as
`/world?measure=SP.DYN.LE00.IN&with=CHN,WLD`. `frontend/scripts/export_world.py` prepares
its list of questions and countries in `world.json`.

The tests repeat steps 3 and 4 and fail if a committed file differs. `frontend/src/headlines.js` picks the figures for the "India today" cards from it, and a test fails if one is typed into the page text.

## Add a measure to the dashboard

1. Add the measure to `national()` or `WORLD` in `frontend/scripts/export_overview.py`.
   Start a new run wherever the publisher changed the base year, survey or definition.
2. Write its question and answer in `frontend/scripts/questions.py`. Their order there is the order on the page.
3. Describe it in `frontend/src/content/measures.js`, using the publisher's definition.
4. Run `frontend/scripts/export_overview.py`, then `frontend/scripts/export_pages.py`.
5. Check the value and the change against the publisher's own page.

## Add a measure to the state pages

1. Write its question and answer in `frontend/scripts/state_measures.py`. The figure is shown
   right after the question, so it must answer it. Mark totals, which are not compared between states.
2. Read its figures in `frontend/scripts/export_states.py`, and say why a state can be missing.
   Keep an earlier figure only if the survey and the state's boundary are the same.
3. Check [the findings](FINDINGS.md) for a limit on comparing states. Health insurance has one.
4. Run `frontend/scripts/export_states.py`, then the tests.

## Add a measure to the World page

1. Check that the publisher allows open reuse. The World Bank shows the licence of each indicator,
   and some belong to other publishers with their own terms.
2. Add its code, name and unit to `WDI` or `WEO` in `frontend/scripts/fetch_world.py`. Add it to `TOTALS`
   if the World Bank adds it up for groups of countries.
3. Write its question in `frontend/scripts/world_measures.py`, without naming India.
4. Run `frontend/scripts/fetch_world.py` with the code, then `frontend/scripts/export_world.py`.
5. Compare the world figure and a few countries with the publisher's page. If a figure cannot be right,
   leave it out in `drop_errors()` and say why.

## Change a study chapter

1. Write the words in `frontend/src/content/study.js`. Each part that states an answer names its finding, such as `G3`.
2. Prepare its figures in `frontend/scripts/study_chapters.py`, using results that are already in `data/`.
3. Run `frontend/scripts/export_pages.py`, then the tests. They fail if an answer does not match its finding.
4. Put a question that cannot be answered fairly in `UNANSWERED`, and say what is missing.

## Languages

The site is written in English. `frontend/src/locales/<code>.json` holds one language as a list
of English texts and their translations, and `frontend/src/i18n.jsx` looks each text up. A text
without a translation is shown in English. The browser downloads only the chosen language, and
`?lang=hi` at the end of an address opens a page in that language.

Figures are never translated by hand. Python writes an answer as a sentence with fields, such as
`{About}*{whole} out of 100* people`, and the page fills the fields in every language. A
translation can move a field or the bold words, but must keep them.

To correct a translation, find the English text in the language's file and change the text beside it.

To add or change English text:

1. Wrap it in `t('...')`, or in `<Text of="...">` when it holds a link or bold words. Text in
   `frontend/src/content/` and in the prepared data is found without this.
2. Run `node frontend/scripts/translations.js` to see what each language lacks.
3. Run `node frontend/scripts/translations.js hi > new.json`, fill in the file, and add it with
   `node frontend/scripts/translations.js hi new.json`. This also drops texts that are no longer used.

To add a language, create its file with `{}` in it, add it to `LANGUAGES` in `i18n.jsx` with a font that
has its letters, and follow steps 2 and 3. The tests check that each translation keeps its fields
and numbers, and that no English is left on the main pages.

The older detailed pages, such as `/findings`, and the publishers' own definitions stay in English and say so.

## Figures in the page text

The headline cards follow the data, but some written explanations still contain
figures. Check these when you refresh a series:

| Text | Goes out of date | Plan |
| --- | --- | --- |
| `WAGE_RECORD` and `RECORD_EXTRAS` in `public.js`, and the chart descriptions in `sinceModel.js` | When a yearly table is updated | Review with each yearly update |
| Clinic descriptions in `todayModel.js`, and `HEALTH_FACILITIES_TODAY` and `HEALTH_SYSTEM_CONTEXT` in `public.js` | With a new edition of the health reports | Review with each edition |
| `PUBLIC_CONTENT` in `public.js` | When a finding is recalculated | Check against `data/verdicts.json` |
| `WGI_PRESENTATION` in `public.js`, which describes how each governance score moved | When the World Bank revises the scores | Check against `data/two_decades.json` |
| `measures.js` and `study.js` in `frontend/src/content/`. They contain few figures, but describe patterns such as "higher in villages", or an event such as the 2021 rebound in quarterly growth | When a measure or finding changes | Read the text beside the new figures |
| `SINCE_LAUNCH` in `public.js` | When a scheme publishes new figures | Review with each update |
| The rest of `PRICE_RECORD` and `WORK_RECORD` in `public.js` | Rarely, because they describe closed series or past survey rounds | Leave as they are |
| `PUBLIC_READINGS` in `public.js` | Not shown on any page | Remove it, or use it |

## Data inputs

The prepared results, editorial text and map geometry that the site displays are
committed under `frontend/src/`, and the cleaned tables under `data/`. Files as
downloaded from a publisher stay out of the repository. The Reserve Bank of India
tables are read from Excel files that the maintainer supplies.

For international frontend series,
`.venv/bin/python frontend/scripts/fetch_world.py` contacts the World Bank and IMF
and writes one file for each measure in `frontend/src/data/world/`, which is committed. Keep
publisher downloads local.

## Update schedule

`pipeline/schedule.toml` records how often each series is released, when the next
update is expected, and which period the site holds. The [data schedule](DATA_SCHEDULE.md)
is generated from it. To see what is overdue, run this from the repository root:

```sh
python3 -m pipeline.schedule
```

It reads only the schedule, so it needs Python 3.11 or later but no other packages.

## Refresh a series

```sh
.venv/bin/python -m pipeline.update --due        # every overdue automatic release
.venv/bin/python -m pipeline.update mospi-cpi    # one release, by its id in schedule.toml
```

The command downloads the figures, rebuilds everything that depends on them and
prints the old and new values for the pull request. It puts a release back as it was
if the download fails, a figure disappears or a finding would change, because those
need a person to look first. Once a changed finding has been agreed, run the command
again with `--accept-findings`.

GitHub runs the same command on Mondays and Thursdays
([update-data.yml](../.github/workflows/update-data.yml)) and opens a pull request with
the report. It never merges. If a release needs a person, the job fails and its summary
says why. The [maintainer guide](MAINTAINING.md) explains what to do next. To run it by hand, open **Actions → Update data → Run workflow**.

### Files supplied by the maintainer

The Reserve Bank of India tables cannot be downloaded by script:

1. Put the Excel files in `data/raw/rbi_subscription/` and keep the names RBI gave them,
   such as `WSS Table No. 02 …`. Git ignores this folder.
2. Run `.venv/bin/python -m pipeline.update rbi-reserves`, or the id of any other
   supplied release. It reads every file in the folder and leaves the other tables alone.
3. Delete the files, or replace them with the next delivery.

`pipeline/sources/rbi_subscription.py` lists the tables that the site uses.

## Prepared data

The site reads these committed files.

| Path | Contents |
| --- | --- |
| `frontend/src/data/dashboard.json` | Prepared readings, comparison results, and source metadata |
| `frontend/src/data/world/`, `worldCountries.json` | International time series, one file for each measure, and the countries they cover |
| `frontend/src/data/world.json` | The questions and countries on the World page |
| `frontend/src/data/overview.json` | The dashboard measures |
| `frontend/src/data/measurePages.json`, `frontend/src/data/study.json` | Figures for full measure pages and study chapters |
| `frontend/src/content/` | Page text and presentation metadata |
| `frontend/src/indiaStates.js` | State outlines for the map |

The build fails if any of them is missing. `vercel.json` holds the deployment
build settings. Publisher data remains subject to each publisher’s terms, and
source details are recorded in the `catalog` section of `dashboard.json`.
Document source vintages, units, availability and comparability limits when changing
a data contract.
