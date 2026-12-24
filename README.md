# India Over Time

India Over Time tracks how India’s economy, public services and social outcomes
have changed. It brings together long-run charts, a fixed-period comparison,
international peers and findings tied to documented decision rules. The
published dashboard shows source dates, gaps and breaks in comparability.
[Visit the live dashboard](https://indiaovertime.com).

This repository builds the published dashboard. It includes the React and
ECharts interface, the prepared data and text the site displays, selected Python
source adapters, and code for assembling benchmarks and comparing periods.
The full data pipeline is maintained separately. See the
[architecture and data guide](docs/ARCHITECTURE.md).

## Local development

Use Node.js 22 and npm.

```sh
npm --prefix frontend ci
npm --prefix frontend run dev
```

Python 3.11 is used for the data tools. The MoSPI adapter can read an optional
`MOSPI_API_TOKEN` from your shell. See [the environment template](.env.example).

## Checks

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m compileall -q analysis pipeline frontend/scripts tests
.venv/bin/python -m unittest discover -s tests
npm --prefix frontend run build
git diff --check
```

To serve the production build locally, run `npm --prefix frontend run preview`.

## Contributing and license

See [Contributing](CONTRIBUTING.md) for pull requests and [Security](SECURITY.md)
for private vulnerability reporting. The source code is licensed under
[Apache 2.0](LICENSE). Publisher materials and data remain subject to their
respective terms.
