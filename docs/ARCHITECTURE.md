# Architecture and data

| Directory | Contents |
| --- | --- |
| `pipeline/` | Source adapters for World Bank WDI and WGI, IMF World Economic Outlook, and MoSPI Household Consumption Expenditure Survey. Adapters record provenance, normalize local inputs and register series metadata. |
| `analysis/` | Peer benchmark assembly and the fixed-period comparison, including coverage checks and sensitivity calculations. |
| `frontend/` | React interface, data models, ECharts components and a script for preparing international series. |
| `tests/` | Offline Python checks of the calculations, adapters and prepared data. |
| `frontend/tests/` | Browser tests that open every page of the built site. |

The published interface displays prepared results. Its domain findings and
fixed-period comparisons use independent rules. The frontend keeps reported
series, reference periods, and missing values separate.

## How a number reaches the page

Take India's GDP growth on the "India & the world" page:

1. The World Bank publishes it through its public API.
2. `frontend/scripts/fetch_world.py` downloads it and writes `frontend/src/data/worldSeries.json`, with the source, unit and date fetched.
3. A pull request shows the changed file. Checks confirm that each measure has a source, a unit and values for India.
4. `frontend/src/worldModel.js` selects the rows for the page, and `Chart.jsx` draws them.
5. Merging to `main` makes Vercel build and publish the site.

Most Indian series arrive through `dashboard.json` instead. The pipeline that produces it is maintained separately, so this repository cannot rebuild that file yet. `frontend/src/headlines.js` picks the figures for the "India today" cards from it, and a test fails if one is typed into the page text.

## Figures in the page text

The headline cards follow the data, but some written explanations still contain
figures. Check these when you refresh a series:

| Text | Goes out of date | Plan |
| --- | --- | --- |
| `PRICE_RECORD.current` and `WORK_RECORD.latest` in `public.js` | Every month | Take the figures from the data before the next price or labour refresh |
| `WAGE_RECORD` and `RECORD_EXTRAS` in `public.js`, and the chart descriptions in `sinceModel.js` | When a yearly table is updated | Review with each yearly update |
| Clinic descriptions in `todayModel.js`, and `HEALTH_FACILITIES_TODAY` and `HEALTH_SYSTEM_CONTEXT` in `public.js` | With a new edition of the health reports | Review with each edition |
| `PUBLIC_CONTENT` in `public.js` | When a finding is recalculated | Check against the results once the pipeline is in this repository |
| `SINCE_LAUNCH` in `public.js` | When a scheme publishes new figures | Review with each update |
| The rest of `PRICE_RECORD` and `WORK_RECORD` in `public.js` | Rarely, because they describe closed series or past survey rounds | Leave as they are |
| `PUBLIC_READINGS` in `public.js` | Not shown on any page | Remove it, or use it |

## Data inputs

The prepared results, editorial text and map geometry that the site displays are
committed under `frontend/src/`. Publisher files and curated tables are held
outside this repository. Values sourced from the Reserve Bank of India’s Weekly
Statistical Supplement are updated from RBI weekly reports.

After checking the relevant publisher terms, run an included adapter from the
repository root with `.venv/bin/python -m pipeline wdi`, or specify `weo` or
`hces_api` in its place. The adapters contact their publishers and write under
the ignored `data/` directory. For international frontend series,
`.venv/bin/python frontend/scripts/fetch_world.py` contacts the World Bank and IMF
and writes `frontend/src/data/worldSeries.json`, which is committed. Keep
publisher downloads local.

## Update schedule

`pipeline/schedule.toml` records how often each series is released, when the next
update is expected, and which period the site holds. The [data schedule](DATA_SCHEDULE.md)
is generated from it. To see what is overdue, run this from the repository root:

```sh
python3 -m pipeline.schedule
```

It reads only the schedule, so it needs Python 3.11 or later but no other packages.

## Prepared data

The dashboard reads these committed inputs from the production data build.

| Path | Contents |
| --- | --- |
| `frontend/src/data/dashboard.json` | Prepared readings, comparison results, and source metadata |
| `frontend/src/data/worldSeries.json` | International time series |
| `frontend/src/content/public.js` | Editorial copy and presentation metadata |
| `frontend/src/indiaStates.js` | State outlines for the map |

The build fails if any of them is missing. `vercel.json` holds the deployment
build settings. Publisher data remains subject to each publisher’s terms, and
source details are recorded in the `catalog` section of `dashboard.json`.
Document source vintages, units, availability and comparability limits when changing
a data contract.
