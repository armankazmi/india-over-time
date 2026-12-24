# 0001. Commit the prepared site data to Git

**Status:** accepted, December 2026

## Context

The site is static and has no server or database. Its data was held outside this repository, so nobody could build the published site from the public code.

## Decision

Commit the prepared data that the site displays. Keep raw publisher files out of Git.

## Consequences

- Anyone can build the full site from a clone, without keys or Python.
- Every change to a published number appears in a pull request and in the history.
- A missing data file fails the build instead of publishing an incomplete page.
- The repository grows with each refresh.
- Committing data republishes it, so each publisher's reuse terms must be checked first.
