"""Metadata catalog for every data series used by the dashboard.

The catalog (data/catalog.json) is the single source of truth for the
trust system (docs/SCOPE.md §5) and the data-freshness footers (§7): the
dashboard renders footers and evidence badges from these fields, never
from hand-typed text. Every series ingested by pipeline/sources/* must
be registered here and pass validate_entry().
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "data" / "catalog.json"

PILLARS = {"economy", "schemes", "social", "governance", "benchmark", "environment"}
COVERAGE = {"national", "state", "district", "international"}
FY_OR_CY = {"FY", "CY"}
FREQUENCIES = {"annual", "quarterly", "monthly", "survey-round", "irregular"}

# Evidence-strength ratings by source class (docs/SCOPE.md §5). A series'
# evidence_strength must equal the rating of its source_class.
SOURCE_CLASS_RATINGS = {
    "national-accounts-rbi": 5,   # MOSPI NAS, RBI: statutory, revised transparently
    "large-survey": 5,            # NFHS/SRS/PLFS/HCES: independent of implementing ministries
    "independent-survey": 4,      # non-government surveys with published methods (for example ASER)
    "legislative-research": 4,    # published parliamentary analysis, cross-checked where possible
    "statutory-audit": 5,         # CAG performance/compliance audits
    "parliament-answer": 4,       # ministry on record, but self-reported
    "admin-mis": 4,               # granular but self-reported by implementers
    "dashboard-counter": 3,       # cumulative counters, no archives/revision trail
    "intl-institution": 5,        # World Bank WDI/WGI, IMF WEO, ILO
    "third-party-index": 4,       # RSF/V-Dem/Freedom House: methodology published, contested
    "press-report": 2,            # never used as evidence, only to locate primary sources
}

# The five freshness-footer fields (docs/SCOPE.md §7), all required as strings.
FRESHNESS_FIELDS = ("last_updated", "reporting_lag", "coverage", "revision_policy")

REQUIRED_FIELDS = {
    "series_id": str,        # e.g. "mospi.gdp_growth_real"
    "name": str,
    "pillar": str,           # PILLARS
    "source": str,           # human-readable source name, e.g. "MOSPI National Accounts"
    "source_class": str,     # SOURCE_CLASS_RATINGS key
    "source_url": str,
    "access_date": str,      # ISO date the artifact was fetched
    "last_updated": str,     # source's own vintage, e.g. "May 2026 (FRE)"
    "reporting_lag": str,    # e.g. "~2 months"
    "coverage": str,         # COVERAGE
    "revision_policy": str,  # e.g. "Revised annually for 3 years"
    "evidence_strength": int,  # 1..5, must match source_class rating
    "caveats": list,         # list[str]; feeds Tab 5 (Data Gaps) aggregation
    "unit": str,
    "fy_or_cy": str,         # FY_OR_CY
    "frequency": str,        # FREQUENCIES
    "reconstructed": bool,   # True for Wayback/parliament reconstructions
}


class CatalogError(ValueError):
    pass


def validate_entry(entry: dict) -> None:
    missing = [k for k in REQUIRED_FIELDS if k not in entry]
    if missing:
        raise CatalogError(f"{entry.get('series_id', '<no id>')}: missing fields {missing}")
    for key, typ in REQUIRED_FIELDS.items():
        if not isinstance(entry[key], typ):
            raise CatalogError(f"{entry['series_id']}: field '{key}' must be {typ.__name__}")
    if entry["pillar"] not in PILLARS:
        raise CatalogError(f"{entry['series_id']}: pillar must be one of {sorted(PILLARS)}")
    if entry["coverage"] not in COVERAGE:
        raise CatalogError(f"{entry['series_id']}: coverage must be one of {sorted(COVERAGE)}")
    if entry["fy_or_cy"] not in FY_OR_CY:
        raise CatalogError(f"{entry['series_id']}: fy_or_cy must be one of {sorted(FY_OR_CY)}")
    if entry["frequency"] not in FREQUENCIES:
        raise CatalogError(f"{entry['series_id']}: frequency must be one of {sorted(FREQUENCIES)}")
    if entry["source_class"] not in SOURCE_CLASS_RATINGS:
        raise CatalogError(
            f"{entry['series_id']}: source_class must be one of {sorted(SOURCE_CLASS_RATINGS)}"
        )
    expected = SOURCE_CLASS_RATINGS[entry["source_class"]]
    if entry["evidence_strength"] != expected:
        raise CatalogError(
            f"{entry['series_id']}: evidence_strength {entry['evidence_strength']} "
            f"does not match source_class '{entry['source_class']}' rating {expected}"
        )
    date.fromisoformat(entry["access_date"])  # raises if malformed
    if not all(isinstance(c, str) for c in entry["caveats"]):
        raise CatalogError(f"{entry['series_id']}: caveats must be a list of strings")


def load() -> dict:
    if not CATALOG_PATH.exists():
        return {"series": []}
    return json.loads(CATALOG_PATH.read_text())


def save(catalog: dict) -> None:
    for entry in catalog["series"]:
        validate_entry(entry)
    ids = [e["series_id"] for e in catalog["series"]]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        raise CatalogError(f"duplicate series_ids: {sorted(dupes)}")
    catalog["series"].sort(key=lambda e: e["series_id"])
    CATALOG_PATH.write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n")


def register(entry: dict) -> None:
    """Upsert one series entry (keyed by series_id) and save."""
    validate_entry(entry)
    catalog = load()
    catalog["series"] = [e for e in catalog["series"] if e["series_id"] != entry["series_id"]]
    catalog["series"].append(entry)
    save(catalog)


def get(series_id: str) -> dict:
    for entry in load()["series"]:
        if entry["series_id"] == series_id:
            return entry
    raise KeyError(series_id)


def freshness_footer(series_id: str) -> str:
    """The five-field footer string rendered under every chart (docs/SCOPE.md §7)."""
    e = get(series_id)
    return (
        f"{e['source']} · Updated {e['last_updated']} · Lag {e['reporting_lag']} · "
        f"Coverage {e['coverage']} · {e['revision_policy']}"
    )


def evidence_stars(series_id: str) -> str:
    n = get(series_id)["evidence_strength"]
    return "★" * n + "☆" * (5 - n)


def validate_all() -> int:
    catalog = load()
    for entry in catalog["series"]:
        validate_entry(entry)
    return len(catalog["series"])
