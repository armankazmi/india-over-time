# Contributing

Thank you for helping. Corrections to data are as welcome as code. Everyone who takes part follows the [code of conduct](CODE_OF_CONDUCT.md).

- **Wrong number or source?** Open a [data error](https://github.com/armankazmi/india-over-time/issues/new/choose) and link the official figure.
- **Want a new measure?** Open a new metric request before writing code.
- **Security problem?** Follow [SECURITY.md](SECURITY.md). Do not open a public issue.

## From idea to live site

1. **Issue.** Start from an issue for anything larger than a typo. It says what is wrong or missing and when the work is done.
2. **Branch.** Create one from an up-to-date `main`. Name it `type/short-description`, for example `fix/map-tooltip` or `data/cpi-november`.
3. **Commits.** Keep each commit to one change (see below).
4. **Pull request.** Fill in the template and write `Closes #12` to link the issue. Keep it small enough to review in one sitting.
5. **Checks.** The Python and Frontend checks must pass.
6. **Review and merge.** The maintainer reviews and merges.

Merging to `main` publishes the site to [indiaovertime.com](https://indiaovertime.com).

Branch types are `feat`, `fix`, `data`, `docs`, `test` and `chore`.

## Commit messages

Write the subject as an instruction, in 72 characters or fewer. Use the body to explain why, if the subject does not make it obvious.

```text
Read headline inflation from the prepared data

The value was typed into the page text, so a data refresh did not
change it.
```

## Changing data

- Use the official publisher. News reports can help you find a figure, but they are not a source.
- Record the source, link, period, unit and date you read it.
- List each changed value in the pull request, with the old and new figures.
- Never estimate a missing value. Leave the gap and explain it.
- Discuss a change to a comparison rule in an issue first, with the periods and series it affects.
- Check the publisher's [reuse terms](docs/DATA_SOURCES.md) before committing its data.
- Keep raw publisher files and credentials out of Git. The only generated data in Git is the site's [prepared data](docs/ARCHITECTURE.md#prepared-data).

## Writing page text

- Correct or add a translation in `frontend/src/locales/`. The [architecture guide](docs/ARCHITECTURE.md#languages) explains how.
- Write for someone who has never studied statistics. Use short sentences and everyday words.
- Say what a number means before saying how it is calculated.
- Say what the number does not show.
- Describe the change. Do not credit or blame anyone for it.
- Take figures from the data instead of typing them. If you must type one, add it to the [list](docs/ARCHITECTURE.md#figures-in-the-page-text).

## Changing the interface

- Check the page at phone and desktop widths, and with the keyboard.
- Include before and after screenshots for visible changes.
- Do not rely on colour alone to carry meaning.

## Writing code

- Match the style of the code around your change.
- Comment only when the reason is not clear from the code, and keep it to one or two lines.

## Using AI tools

You may use tools such as Claude Code and Codex. They read the rules in [AGENTS.md](AGENTS.md).

- You are responsible for what you submit. Read all of it, and be able to explain it yourself.
- Check every figure against the official source. AI tools can invent numbers and links.
- Name the tool in the pull request and say what it did.
- Do not let an agent open issues or pull requests, or reply to people, without your review.

## Before you open a pull request

Follow the [setup guide](docs/SETUP.md), then run the [checks](docs/SETUP.md#run-the-checks). Tests use synthetic inputs or the committed site data, never a live publisher.
