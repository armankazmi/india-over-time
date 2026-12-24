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

## Run it locally

Use Node.js 22 and npm.

```sh
npm --prefix frontend ci
npm --prefix frontend run dev
```

The [setup guide](docs/SETUP.md) covers the data tools, checks and common problems.

## Documentation

| Guide | Use it to |
| --- | --- |
| [Setup](docs/SETUP.md) | Run the site, data tools and checks |
| [Contributing](CONTRIBUTING.md) | Take a change from an issue to the live site |
| [Architecture and data](docs/ARCHITECTURE.md) | See how a number reaches the page |
| [Data schedule](docs/DATA_SCHEDULE.md) | See when each series is updated |
| [Glossary](docs/GLOSSARY.md) | Look up statistical terms and abbreviations |
| [Decisions](docs/decisions/README.md) | Find out why something works the way it does |
| [Agent instructions](AGENTS.md) | Work on the project with a coding agent |

## Contributing and license

See [Contributing](CONTRIBUTING.md) for pull requests and [Security](SECURITY.md)
for private vulnerability reporting. The source code is licensed under
[Apache 2.0](LICENSE). Publisher materials and data remain subject to their
respective terms.
