# 0003. Show forecasts, but keep them out of results

**Status:** accepted, December 2026

## Context

The International Monetary Fund publishes past values and forecasts in one series and does not mark where the forecasts begin. A label for the latest movement compared a past year with a forecast.

## Decision

Treat the current year and later as forecasts in IMF series. Show and mark them, but do not use them in a finding, a comparison or a label.

Leave out the statistics ministry's advance estimates of yearly GDP, which it makes before the year is over. Use the figure once the provisional estimate is published.

## Consequences

- A label describes only years that have ended.
- Labels can be a year behind the newest value on the page.
- In January the year that has just ended counts as reported, although the IMF may still be estimating it.
