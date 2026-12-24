"""Find RBI Handbook tables by title, because their numbers change between editions."""
from __future__ import annotations

import re
import unicodedata
from typing import NamedTuple

class Identity(NamedTuple):
    title: str      # as printed in the HBS 2025-26 listing
    part: str       # "PART I" annual, "PART II" quarterly/monthly, "PART III" less than monthly
    prior: int      # number in HBS 2024-25, kept as history
    recorded: int   # number in HBS 2025-26, kept so renumbering can be reported


# Nothing resolves by number. The numbers are evidence, not lookup keys.
TABLE_IDENTITY = {
    "macro_constant":         Identity("Macro-Economic Aggregates (At Constant Prices)",
                                       "PART I", 2, 2),
    "gva_components":         Identity("Components of Gross Value Added At Basic Prices",
                                       "PART I", 3, 3),
    "gcf":                    Identity("Institutional Sector-Wise Gross Capital Formation "
                                       "(At Current Prices) (Base Year: 2011-12)",
                                       "PART I", 13, 13),
    "cpi_annual":             Identity("Consumer Price Index - Annual Average",
                                       "PART I", 37, 34),
    # PART I, not the identically titled monthly (167) or fortnightly (212) tables.
    "scb_aggregates":         Identity("Scheduled Commercial Banks - Select Aggregates",
                                       "PART I", 44, 41),
    "centre_deficits":        Identity("Key Deficit Indicators of the Central Government",
                                       "PART I", 89, 86),
    "centre_receipts":        Identity("Central Government Receipts - Major Components",
                                       "PART I", 90, 87),
    "centre_expenditure":     Identity("Major Heads of Expenditure of the Central Government",
                                       "PART I", 92, 89),
    "centre_capex_budgetary": Identity("Gross Capital Formation from Budgetary Resources of the "
                                       "Central Government", "PART I", 95, 92),
    "centre_liabilities":     Identity("Outstanding Liabilities of Central Government",
                                       "PART I", 107, 104),
    "inr_rates":              Identity("Exchange Rate of the Indian Rupee vis-à-vis the SDR, "
                                       "US Dollar, Pound Sterling, D.M./Euro and Japanese Yen "
                                       "(Calendar Year - Annual Average)", "PART I", 135, 132),
    # PART I, not the identically titled monthly (210) or weekly (215) tables.
    "forex_reserves":         Identity("Foreign Exchange Reserves", "PART I", 147, 144),
    "cpi_monthly":            Identity("Consumer Price Index - Monthly", "PART II", 162, 163),
    # Constant prices (227), not the current-prices table (226) that sits beside it and
    # differs only in the parenthetical.
    "growth_rates_constant":  Identity("Select Macro-Economic Aggregates - Growth and "
                                       "Investment Rates (At Constant Prices)",
                                       "PART IV", 226, 227),
    "centre_fiscal_ratios":   Identity("Select Fiscal Indicators of the Central Government "
                                       "(As Percentage to GDP)", "PART IV", 236, 237),
    "govt_debt_ratios":       Identity("Select Debt Indicators of Central and State Governments "
                                       "(As Percentage to GDP)", "PART IV", 239, 240),
}


class TitleResolutionError(RuntimeError):
    """A slug's title is absent from, or ambiguous in, the listing."""


def normalise(title: str) -> str:
    """Fold the differences that are typographic, keep the ones that are semantic."""
    text = unicodedata.normalize("NFKD", title)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.replace("–", "-").replace("—", "-").replace("’", "'")
    text = re.sub(r"[^a-z0-9]+", " ", text.lower())
    return re.sub(r"\s+", " ", text).strip()


def resolve(slug: str, listing: dict[int, str], parts: dict[int, str]) -> int:
    """Table number for `slug` in this edition, or raise. Ambiguity is an error,
    never a choice.
    """
    if slug not in TABLE_IDENTITY:
        raise TitleResolutionError(f"{slug!r} is not a curated table")
    identity = TABLE_IDENTITY[slug]
    wanted = normalise(identity.title)
    hits = sorted(number for number, title in listing.items() if normalise(title) == wanted)
    if not hits:
        raise TitleResolutionError(
            f"{slug!r}: title not found in listing - {identity.title!r}. "
            f"The edition renamed or dropped it; re-curate TABLE_IDENTITY before refreshing.")
    if len(hits) > 1:
        narrowed = [number for number in hits if parts.get(number) == identity.part]
        if len(narrowed) != 1:
            raise TitleResolutionError(
                f"{slug!r}: title matches tables {hits} "
                f"(parts {[parts.get(n) for n in hits]}); {identity.part} selects {narrowed}. "
                f"Resolve by hand; do not guess.")
        return narrowed[0]
    if parts.get(hits[0]) != identity.part:
        raise TitleResolutionError(
            f"{slug!r}: table {hits[0]} matches the title but sits in "
            f"{parts.get(hits[0])!r}, not {identity.part!r}. A table that changes Part has "
            f"changed frequency; re-curate before refreshing.")
    return hits[0]


def renumbering(listing: dict[int, str], parts: dict[int, str]) -> dict[str, tuple[int, int]]:
    """{slug: (recorded_number, number_now)} for every table whose number moved."""
    moved = {}
    for slug, identity in TABLE_IDENTITY.items():
        now = resolve(slug, listing, parts)
        if now != identity.recorded:
            moved[slug] = (identity.recorded, now)
    return moved
