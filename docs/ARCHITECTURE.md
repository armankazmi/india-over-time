# Architecture and data

| Directory | Contents |
| --- | --- |
| `pipeline/` | Source adapters for World Bank WDI and WGI, IMF World Economic Outlook, and MoSPI Household Consumption Expenditure Survey. Adapters record provenance, normalize local inputs and register series metadata. |
| `analysis/` | Peer benchmark assembly and the fixed-period comparison, including coverage checks and sensitivity calculations. |
| `frontend/` | React interface, data models, ECharts components and a script for preparing international series. |
| `tests/` | Offline checks using synthetic inputs. |

The published interface displays prepared results. Its domain findings and
fixed-period comparisons use independent rules. The frontend keeps reported
series, reference periods, and missing values separate.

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
