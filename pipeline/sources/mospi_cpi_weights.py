"""Basket weights and item counts for the 2024-base CPI, from MoSPI's FAQ."""
from __future__ import annotations

import hashlib
import json
from datetime import date

import pandas as pd

from .. import catalog


SOURCE_URL = (
    "https://www.mospi.gov.in/uploads/documents/documents/"
    "1770891066052-Annexure_V.pdf"
)
SOURCE_NAME = "Frequently Asked Questions (FAQs) on CPI 2024 Series"
RAW_DIR = catalog.ROOT / "data" / "raw" / "mospi_cpi_weights"
RECORD = RAW_DIR / "source.json"
TIDY_PATH = catalog.ROOT / "data" / "tidy" / "mospi_cpi_2024_weights.parquet"

# Q39. Division-wise weights, both series stated on the CPI 2024 structure. (division,
# rural_2012, rural_2024, urban_2012, urban_2024, comb_2012, comb_2024)
DIVISION_WEIGHTS = [
    ("Food and beverages", 50.922, 41.983, 32.811, 30.251, 42.617, 36.753),
    ("Paan, tobacco and intoxicants", 3.263, 3.733, 1.363, 2.065, 2.380, 2.989),
    ("Clothing and footwear", 7.357, 7.123, 5.571, 5.464, 6.527, 6.383),
    ("Housing, water, electricity, gas and other fuels",
     7.983, 11.764, 27.294, 25.000, 16.888, 17.665),
    ("Furnishings, household equipment and routine household maintenance",
     3.632, 4.609, 3.701, 4.296, 3.656, 4.469),
    ("Health", 6.839, 6.764, 4.820, 5.275, 5.900, 6.100),
    ("Transport", 5.645, 8.644, 7.129, 8.985, 6.394, 8.796),
    ("Information and communication", 2.818, 3.647, 3.906, 3.563, 3.323, 3.609),
    ("Recreation, sport and culture", 1.463, 1.359, 1.634, 1.710, 1.547, 1.516),
    ("Education services", 2.468, 2.383, 4.720, 4.515, 3.513, 3.333),
    ("Restaurants and accommodation services",
     3.248, 2.841, 3.489, 3.978, 3.246, 3.348),
    ("Personal care, social protection and miscellaneous goods and services",
     4.362, 5.150, 3.566, 4.899, 4.006, 5.038),
]

# Q15.
ITEM_COUNTS = [
    ("all items", 299, 358),
    ("goods", 259, 308),
    ("services", 40, 50),
    ("top-level categories", 6, 12),
]


def fetch() -> None:
    """Record the document this transcription came from."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    if RECORD.exists():
        return
    payload = {
        "url": SOURCE_URL,
        "document": SOURCE_NAME,
        "access_date": date.today().isoformat(),
        "questions_transcribed": ["Q15 (weighted items)", "Q39 (division weights)"],
        "transcription_sha256": hashlib.sha256(
            json.dumps([DIVISION_WEIGHTS, ITEM_COUNTS], sort_keys=True).encode()
        ).hexdigest(),
    }
    RECORD.write_text(json.dumps(payload, indent=2) + "\n")


def _frame() -> pd.DataFrame:
    record = json.loads(RECORD.read_text())
    rows = []
    for division, r12, r24, u12, u24, c12, c24 in DIVISION_WEIGHTS:
        for sector, w2012, w2024 in (("Rural", r12, r24), ("Urban", u12, u24),
                                     ("Combined", c12, c24)):
            rows.append({
                "measure": "division_weight", "division": division,
                "sector": sector, "cpi_2012": w2012, "cpi_2024": w2024,
                "unit": "% of the basket",
            })
    for label, old, new in ITEM_COUNTS:
        rows.append({
            "measure": "weighted_items", "division": label,
            "sector": "All India", "cpi_2012": float(old), "cpi_2024": float(new),
            "unit": "items",
        })
    frame = pd.DataFrame(rows)
    frame["source_ref"] = RECORD.name
    frame["source_url"] = SOURCE_URL
    frame["access_date"] = record["access_date"]

    weights = frame[frame.measure.eq("division_weight")]
    if len(weights) != len(DIVISION_WEIGHTS) * 3:
        raise ValueError("division weight table is incomplete")
    for sector, chunk in weights.groupby("sector"):
        for column in ("cpi_2012", "cpi_2024"):
            total = round(float(chunk[column].sum()), 2)
            if abs(total - 100) > 0.05:
                raise ValueError(f"{sector} {column} weights sum to {total}, not 100")
    counts = frame[frame.measure.eq("weighted_items")].set_index("division")
    if (counts.loc["goods", "cpi_2024"] + counts.loc["services", "cpi_2024"]
            != counts.loc["all items", "cpi_2024"]):
        raise ValueError("goods and services do not sum to the item total")
    # The twelve divisions are the same twelve the weight table lists, so the two halves
    # of this file have to agree about how many there are.
    if counts.loc["top-level categories", "cpi_2024"] != len(DIVISION_WEIGHTS):
        raise ValueError("the division count disagrees with the weight table")
    return frame


def tidy() -> None:
    TIDY_PATH.parent.mkdir(parents=True, exist_ok=True)
    _frame().to_parquet(TIDY_PATH, index=False)


def register() -> None:
    record = json.loads(RECORD.read_text())
    catalog.register({
        "series_id": "mospi.cpi_2024_weights",
        "name": "CPI 2024 basket weights and item counts (CPI 2012 vs CPI 2024)",
        "pillar": "economy", "source": f"MoSPI — {SOURCE_NAME}",
        "source_class": "national-accounts-rbi", "source_url": SOURCE_URL,
        "access_date": record["access_date"],
        "last_updated": "CPI 2024 base revision (FAQ, February 2026)",
        "reporting_lag": "published once with the base revision",
        "coverage": "national",
        "revision_policy": "Fixed for the life of the base; MoSPI plans revisions every three to five years",
        "evidence_strength": catalog.SOURCE_CLASS_RATINGS["national-accounts-rbi"],
        "caveats": [
            "Transcribed from the publisher's FAQ document, not from an API.",
            "Both weight columns are stated on the CPI 2024 (COICOP-2018) structure. "
            "The 2012 column is MoSPI's restatement of the old basket on the new "
            "classification, not the 2012 series' own published group weights: on the "
            "old classification the food share falls from 45.86% to 40.10%, on the new "
            "one from 42.62% to 36.75%. The two framings are never mixed.",
            "Weights come from HCES 2023-24; base-period prices were collected over "
            "calendar 2024.",
            "Held as context. No registered rule reads this series.",
        ],
        "unit": "% of the basket / count of items", "fy_or_cy": "CY",
        "frequency": "irregular", "reconstructed": False,
    })
