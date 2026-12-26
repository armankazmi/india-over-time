# India Over Time

[![Checks](https://github.com/armankazmi/india-over-time/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/armankazmi/india-over-time/actions/workflows/checks.yml)

India Over Time shows how India’s economy, public services and daily life have
changed, using official statistics and plain words. Every figure has its source
and date, and gaps are shown rather than filled.

[Visit the live site](https://indiaovertime.com), or read [why I am building this](docs/VISION.md).

[![The dashboard, with eight topics to choose from and questions such as “Are prices rising?” answered in a sentence and two bars](docs/images/dashboard.png)](https://indiaovertime.com)

*The dashboard in December 2026. The live site has the latest figures.*

| Page | What it shows |
| --- | --- |
| Dashboard | Everyday questions in eight topics, such as “Are prices rising?”, answered in plain words |
| States | Each state’s figures next to India’s, opened from a map or a list |
| World | India beside any country, on charts that play through the years |
| Study | A draft study of India before and after 2014, and the questions it cannot answer |
| Method | Where the figures come from and how to read them |

The main pages can be read in English and Hindi. More Indian languages are
[planned](https://github.com/armankazmi/india-over-time/issues/16).

## Run it locally

You need Node.js 22. The site's data is in the repository, so there are no keys to set up.

```sh
npm --prefix frontend ci
npm --prefix frontend run dev
```

## Learn more

- [Contributing](CONTRIBUTING.md): set up, make a change and open a pull request
- [Architecture](docs/ARCHITECTURE.md): how a number reaches the page, and how to add a measure or a language
- [Data sources](docs/DATA_SOURCES.md): the publishers and their reuse terms
- [Maintaining](docs/MAINTAINING.md): update the data, publish and undo

The code is licensed under [Apache 2.0](LICENSE). The data stays under
[each publisher’s terms](docs/DATA_SOURCES.md).
