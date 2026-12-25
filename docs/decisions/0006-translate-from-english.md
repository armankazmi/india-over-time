# 0006. Translate the site from its English text

**Status:** accepted, December 2026

## Context

Most people in India do not read English easily, so the site should be readable in the languages of the Eighth Schedule of the Constitution. It has about 1,900 texts, and many of them hold figures that change with each update.

## Decision

Use the English text itself as the key of each translation. Show the English text when a translation is missing. Translate sentences with fields, and fill the figures in afterwards, so that a figure can never differ between languages. Keep the digits 0 to 9 in every language.

A computer writes the first translation. The site says so in every language except English, asks readers to report mistakes, and treats the English text as the correct one.

Do not guess a reader's language. They choose it, and the browser remembers it.

## Consequences

- Changing an English text removes its translation until someone translates it again. `frontend/scripts/translations.js` lists what is missing.
- A data update can go ahead when a translation is missing.
- A person who reads the language should check it before anyone relies on its wording.
