# 0002. Propose data updates and let a person publish them

**Status:** accepted, December 2026

## Context

Publishers release figures daily to yearly, and often revise old ones. Updating by hand left figures out of date. Publishing automatically could put a wrong figure or a changed finding on the site without anyone noticing.

## Decision

A scheduled job downloads overdue releases and opens a pull request that lists the old and new values. It never merges. It puts a release back as it was if a download fails, a figure disappears or a finding would change.

## Consequences

- Every new figure is seen by a person before it is public.
- A finding changes only when the maintainer accepts it.
- The site falls behind if nobody reviews the pull requests.
- Files that only the maintainer can supply still need a manual step.
