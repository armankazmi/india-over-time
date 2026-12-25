# 0005. Show the dashboard as everyday questions

**Status:** accepted, December 2026

## Context

The dashboard had grown to 60 tiles, each with a statistical name, a percentage and a small line chart. That suits people who already read statistics, but the site is meant for everyone.

## Decision

Show each measure as a question with a one-sentence answer and a picture of an earlier and the latest figure. Show one topic at a time, chosen from eight pictures. Nothing moves by itself.

Write shares as "81 out of 100 people", which is [easier to understand](https://hsph.harvard.edu/research/health-communication/resources/tips-for-using-numbers) than a percentage. Slides that advance on a timer were considered and rejected, because [people overlook them or cannot read them in time](https://www.nngroup.com/articles/auto-forwarding/).

## Consequences

- Python writes the answers from the published figures, so they follow each update.
- An answer may round a share to a whole number and then says "about". The published figure is always shown beside the picture.
- A new measure needs a question and an answer. A test fails without them.
- An answer that has no wording for a figure below zero stops the export, so that someone can write it.
