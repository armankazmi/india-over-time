"""Decide which differences in a new Handbook edition need a person to look."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import pandas as pd

from . import parity

# Who reads what.

# Named with the rule so that an escalation report can say who to ask.
RUBRIC_READ = {
    "centre_receipts": "E10 direct-tax share; Two Decades receipts metrics",
    "centre_expenditure": "E2 capital-expenditure share; Two Decades expenditure metrics",
    "centre_liabilities": "E7 debt stock",
    "centre_fiscal_ratios": "E7 interest-to-revenue; Two Decades fiscal ratios",
    "cpi_annual": "E4 rural-wage deflator (CPI-AL)",
    "govt_debt_ratios": "E7 counter-metric, Union debt-to-GDP",
}

TWO_DECADES_READ = {
    "centre_receipts", "centre_expenditure", "centre_liabilities",
    "centre_fiscal_ratios", "govt_debt_ratios",
}

# Question rules use their own windows; this is the widest span either owner scores, so
# a cell inside it is treated as scored by default.
SCORED_SPAN = (2005, 2024)

# Per-table tolerance for a changed historical value, in that table's own unit, as
# (absolute, relative).
TOLERANCE: dict[str, tuple[float, float]] = {}

# Tables this runner does not refresh and cannot compare. Derived from the source
# registry so it cannot drift from what the runner actually rebuilds.
OUT_OF_SCOPE = {slug for slug, kind in parity.rbi_hbs.TABLES.values()
                if kind == "monthly_panels"}

_ESTIMATE_NOTE = re.compile(
    r"[Dd]ata for (?P<re_fy>\d{4}-\d{2}) are Revised Estimates?"
    r".{0,40}?data for (?P<be_fy>\d{4}-\d{2}) are Budget Estimates?",
    re.S,
)


def readers(slug: str) -> str:
    """Which rule owners read this table, as one sentence, or empty if none. Both
    owners are named where both apply.
    """
    owners = []
    if slug in RUBRIC_READ:
        owners.append(RUBRIC_READ[slug])
    if slug in TWO_DECADES_READ:
        owners.append("analysis/two_decades.py, which a refresh may not change")
    return "; ".join(owners)


def _fy(label: str) -> int:
    """FY2026 for '2025-26', matching the convention in the tidy layer."""
    return int(label[:4]) + 1


def estimate_status(grid: pd.DataFrame) -> dict[int, str]:
    """{fiscal year: 'RE' | 'BE'} as the sheet's own notes state it."""
    for value in grid.iloc[:, 1]:
        if not isinstance(value, str):
            continue
        found = _ESTIMATE_NOTE.search(value)
        if found:
            return {_fy(found["re_fy"]): "RE", _fy(found["be_fy"]): "BE"}
    return {}


@dataclass(frozen=True)
class Finding:
    slug: str
    kind: str
    detail: str
    blocking: bool
    item: str | None = None
    fy: int | None = None

    def __str__(self) -> str:
        where = f" {self.item} FY{self.fy}" if self.item else ""
        return f"[{'STOP' if self.blocking else 'note'}] {self.slug}{where}: {self.kind} — {self.detail}"


@dataclass
class Decision:
    findings: list[Finding] = field(default_factory=list)
    accepted_periods: dict[str, list[int]] = field(default_factory=dict)

    @property
    def blocking(self) -> list[Finding]:
        return [f for f in self.findings if f.blocking]

    @property
    def clean(self) -> bool:
        return not self.blocking

    def add(self, finding: Finding) -> None:
        self.findings.append(finding)


def _within_tolerance(slug: str, old: float, new: float) -> bool:
    absolute, relative = TOLERANCE.get(slug, (0.0, 0.0))
    if absolute == 0.0 and relative == 0.0:
        return False
    gap = abs(new - old)
    return gap <= absolute or (old != 0 and gap / abs(old) <= relative)


def classify(result: parity.TableParity, estimates: dict[int, str],
             held_estimates: dict[int, str]) -> Decision:
    """Everything one table's parity result means for a write. Decides; writes
    nothing.
    """
    decision = Decision()

    if result.error:
        if result.slug in OUT_OF_SCOPE:
            # The monthly table is not comparable by this runner and is not refreshed by
            # it either.
            decision.add(Finding(
                result.slug, "not compared",
                "the monthly table keys on (panel, month) in its own parquet and "
                "is outside this runner; it stays at its held vintage",
                blocking=False))
        else:
            decision.add(Finding(result.slug, "table absent or unresolved", result.error,
                                 blocking=True))
        return decision

    if result.fold_refused:
        # Two labels differing only in case, carrying different values. Picking either
        # is picking a quantity at random.
        decision.add(Finding(result.slug, "label collision", result.fold_refused,
                             blocking=True))
        return decision

    # Dropping or renaming an item is not the same risk as gaining one.
    if result.dropped_items:
        decision.add(Finding(
            result.slug, "item labels dropped or renamed",
            f"{len(result.dropped_items)} dropped ({', '.join(result.dropped_items[:3])}…), "
            f"{len(result.gained_items)} gained; analysis selects on the label, so a "
            "rename is a rule decision, never a guess",
            blocking=True))
    elif result.gained_items:
        decision.add(Finding(
            result.slug, "new items",
            f"{len(result.gained_items)} gained, none dropped: "
            f"{', '.join(result.gained_items[:3])}…",
            blocking=False))

    changed = result.folded_changed if result.folded_overlap else result.changed
    for item, fy, old, new in changed:
        status = estimates.get(fy) or held_estimates.get(fy)
        if status:
            decision.add(Finding(
                result.slug, "estimate reclassified",
                f"{status} in one edition, not the other: {old} -> {new}; "
                "not a revision of the same quantity",
                blocking=False, item=item, fy=fy))
            continue
        owners = readers(result.slug)
        if owners and SCORED_SPAN[0] <= fy <= SCORED_SPAN[1]:
            decision.add(Finding(
                result.slug, "revision inside a scored window",
                f"{old} -> {new}; read by {owners}. A rule owner decides this, "
                "not a refresh",
                blocking=True, item=item, fy=fy))
            continue
        if _within_tolerance(result.slug, old, new):
            decision.add(Finding(
                result.slug, "revision within the registered tolerance",
                f"{old} -> {new}", blocking=False, item=item, fy=fy))
            continue
        decision.add(Finding(
            result.slug, "revision outside any registered tolerance",
            f"{old} -> {new}", blocking=True, item=item, fy=fy))

    if result.periods_gained:
        decision.accepted_periods[result.slug] = list(result.periods_gained)
        decision.add(Finding(
            result.slug, "new periods",
            f"FY{', FY'.join(str(p) for p in result.periods_gained)}",
            blocking=False))
    return decision
