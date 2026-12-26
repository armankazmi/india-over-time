# Contributing

Thank you for helping. A corrected number is as welcome as code. Everyone who takes part follows the [code of conduct](CODE_OF_CONDUCT.md).

- **Wrong number, or an idea for a new measure?** [Open an issue](https://github.com/armankazmi/india-over-time/issues/new/choose) with a link to the official figure.
- **Security problem?** Follow [SECURITY.md](SECURITY.md). Do not open a public issue.

## Set up

You need Git, Node.js 22 and Google Chrome.

```sh
npm --prefix frontend ci
npm --prefix frontend run dev
```

Python 3.11 or later is needed only to change data or Python code:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
```

## Make a change

1. Start from an issue for anything larger than a typo.
2. [Fork the repository](https://github.com/armankazmi/india-over-time/fork) and branch from an up-to-date `main`. Name the branch `type/short-description`, such as `fix/map-tooltip`. Types are `feat`, `fix`, `data`, `docs`, `test` and `chore`.
3. Write the commit subject as an instruction, in 72 characters or fewer.
4. Run the checks below, open a pull request into `main` and fill in the template.

```sh
npm --prefix frontend run lint
npm --prefix frontend run build    # the tests use this build
npm --prefix frontend test
.venv/bin/python -m ruff check .
.venv/bin/python -m unittest discover -s tests
```

## Review and approval

Merging to `main` publishes the site, so GitHub blocks a merge until:

- the Python and Frontend checks pass
- the maintainer, [@armankazmi](https://github.com/armankazmi), approves the latest version. A new commit needs a new approval
- every review comment is resolved

Only the maintainer merges. A pull request may be declined if its figures cannot be traced to an official source.

## Rules

**Data**

- Take figures from the official publisher, and record the source, link, period, unit and date you read it.
- Never estimate a missing value. Leave the gap and explain it.
- List every changed value in the pull request, old and new.
- Check the publisher's [reuse terms](docs/DATA_SOURCES.md). Keep raw files and credentials out of Git.

**Text**

- Write for someone who has never studied statistics.
- Say what a number shows and what it does not. Do not credit or blame anyone for it.
- Take figures from the data instead of typing them.

**Interface**

- Check the page at phone and desktop widths, and with the keyboard.
- Do not rely on colour alone to carry meaning.

**AI tools**

- You may use them. They read [AGENTS.md](AGENTS.md).
- Read everything you submit, check every figure against its source, and name the tool in the pull request.
