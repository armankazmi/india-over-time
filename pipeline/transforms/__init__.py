"""Shared transforms: Indian fiscal-year handling and state/UT canonicalization."""
from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATES_CSV = ROOT / "data" / "reference" / "states.csv"


def fy_of(d: date) -> int:
    """Fiscal year (by ending calendar year) containing date d."""
    return d.year + 1 if d.month >= 4 else d.year


def fy_label(fy: int) -> str:
    return f"FY{fy}"


def fy_span(fy: int) -> tuple[date, date]:
    """Start and end dates of an Indian fiscal year."""
    return date(fy - 1, 4, 1), date(fy, 3, 31)


def parse_fy(text: str) -> int:
    """Parse 'FY2014', '2013-14', '2013-2014' → 2014."""
    t = text.strip().replace("–", "-")
    if t.upper().startswith("FY"):
        return int(t[2:])
    if "-" in t:
        start, end = t.split("-", 1)
        start_i = int(start)
        end_i = int(end)
        if end_i < 100:
            end_i += (start_i // 100) * 100
            if end_i < start_i:  # e.g. 1999-00
                end_i += 100
        if end_i != start_i + 1:
            raise ValueError(f"not a fiscal-year span: {text!r}")
        return end_i
    raise ValueError(f"cannot parse fiscal year: {text!r}")


def load_states() -> list[dict]:
    with STATES_CSV.open() as f:
        return list(csv.DictReader(f))


# Common variant spellings found across ministry datasets → canonical names.
_NAME_VARIANTS = {
    "orissa": "Odisha",
    "pondicherry": "Puducherry",
    "uttaranchal": "Uttarakhand",
    "nct of delhi": "Delhi",
    "delhi (nct)": "Delhi",
    "jammu & kashmir": "Jammu and Kashmir",
    "j&k": "Jammu and Kashmir",
    "a & n islands": "Andaman and Nicobar Islands",
    "andaman & nicobar islands": "Andaman and Nicobar Islands",
    "dadra & nagar haveli": "Dadra and Nagar Haveli",
    "daman & diu": "Daman and Diu",
    "dadra & nagar haveli and daman & diu": "Dadra and Nagar Haveli and Daman and Diu",
    "dnh & dd": "Dadra and Nagar Haveli and Daman and Diu",
    "chattisgarh": "Chhattisgarh",
    "telengana": "Telangana",
}


def canonical_state(name: str) -> str:
    """Canonicalize a state/UT name; raises KeyError if unrecognized."""
    cleaned = " ".join(name.strip().split())
    key = cleaned.lower()
    if key in _NAME_VARIANTS:
        return _NAME_VARIANTS[key]
    known = {row["name"].lower(): row["name"] for row in load_states()}
    if key in known:
        return known[key]
    raise KeyError(f"unrecognized state/UT name: {name!r}")
