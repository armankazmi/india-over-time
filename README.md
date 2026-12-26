# India Over Time

[![Checks](https://github.com/armankazmi/india-over-time/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/armankazmi/india-over-time/actions/workflows/checks.yml)

India Over Time shows how India’s economy, public services and social outcomes
have changed, using official statistics and plain words. Every figure has its
source and date, and gaps are shown rather than filled.
[Visit the live site](https://indiaovertime.com), or read [why I am building this](docs/VISION.md).

| Page | What it shows |
| --- | --- |
| Dashboard | 60 everyday questions in eight topics, answered in plain words. Each links to a page that explains the measure |
| States | Each state’s figures next to India’s, opened from a map or a list |
| World | India beside any country, on charts that play through the years |
| Study | A draft study of India before and after 2014, and the questions it cannot answer |
| Method | Sources, rules and known gaps |

This repository contains the whole project: the Python pipeline that collects
official figures, the rules that turn them into findings, the prepared data, and
the React and ECharts site. See the [architecture and data guide](docs/ARCHITECTURE.md).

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
| [Vision](docs/VISION.md) | See why the project exists, what data belongs here and what the study asks |
| [Setup](docs/SETUP.md) | Run the site, data tools and checks |
| [Contributing](CONTRIBUTING.md) | Take a change from an issue to the live site |
| [Architecture and data](docs/ARCHITECTURE.md) | See how a number reaches the page |
| [Data sources](docs/DATA_SOURCES.md) | See where the figures come from and how they may be reused |
| [Data schedule](docs/DATA_SCHEDULE.md) | See when each series is updated |
| [Findings](docs/FINDINGS.md) | Read the rule behind each finding |
| [Glossary](docs/GLOSSARY.md) | Look up statistical terms and abbreviations |
| [Decisions](docs/decisions/README.md) | Find out why something works the way it does |
| [Maintainer guide](docs/MAINTAINING.md) | Review data updates, publish and undo a change |
| [Agent instructions](AGENTS.md) | Work on the project with a coding agent |

## Contributing and license

See [Contributing](CONTRIBUTING.md) for pull requests, the
[code of conduct](CODE_OF_CONDUCT.md) for how we treat each other, and
[Security](SECURITY.md) for private vulnerability reporting. The source code is
licensed under [Apache 2.0](LICENSE). The data stays under
[each publisher’s terms](docs/DATA_SOURCES.md).
