"""Births, deaths and life expectancy, from Sample Registration System reports."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path

import pandas as pd
import pdfplumber
import requests

from .. import catalog

RAW = catalog.ROOT / "data" / "raw" / "orgi_srs"
MANIFEST = RAW / "manifest.json"
TIDY = catalog.ROOT / "data" / "tidy"
NATIONAL = TIDY / "srs_vitals.parquet"
STATES = TIDY / "srs_state_outcomes.parquet"

FILES = {
    "statistical_2014": {
        "name": "SRS_STAT_2014.pdf",
        "url": "https://censusindia.gov.in/nada/index.php/catalog/34787/download/38475/SRS_STAT_2014.pdf",
        "sha256": "5b8aa01e28cf8f3a0579ff0e3803a29677b3d57effb375aac7428e49837d6892",
        "pages": 257,
    },
    "statistical_2024": {
        "name": "SRS_STAT_2024.pdf",
        "url": "https://censusindia.gov.in/nada/index.php/catalog/47152/download/51396/SRS_STAT_2024.pdf",
        "sha256": "f922a4a817e612c78a7827e4f526f69dc433d68c4af287b76d418337637c946a",
        "pages": 363,
    },
    "mmr_2022_24": {
        "name": "SRS_MMR_Bulletin_2022_2024.pdf",
        "url": "https://censusindia.gov.in/nada/index.php/catalog/47151/download/51395/SRS_MMR_Bulletin_2022_2024.pdf",
        "sha256": "64496bdb2e245415b4fc682d01f56f14446d986c08723f3f74f4e51c0d5cb634",
        "pages": 4,
    },
    "life_2020_24": {
        "name": "SRS_Abridged_Life_Tables_2020_2024.pdf",
        "url": "https://censusindia.gov.in/nada/index.php/catalog/47148/download/51393/SRS-Abridged_Life_Tables_2020-2024.pdf",
        "sha256": "148629ce39c9956fa6a2444ad606394b9104d40f9ac6efcebb1da7336461f19f",
        "pages": 69,
    },
}

BIG_STATES = [
    "India", "Andhra Pradesh", "Assam", "Bihar", "Chhattisgarh", "Delhi",
    "Gujarat", "Haryana", "Himachal Pradesh", "Jammu & Kashmir", "Jharkhand",
    "Karnataka", "Kerala", "Madhya Pradesh", "Maharashtra", "Odisha", "Punjab",
    "Rajasthan", "Tamil Nadu", "Telangana", "Uttar Pradesh", "Uttarakhand",
    "West Bengal",
]
SMALL_STATES_UTS = [
    "Arunachal Pradesh", "Goa", "Manipur", "Meghalaya", "Mizoram", "Nagaland",
    "Sikkim", "Tripura", "A & N Islands", "Chandigarh",
    "Dadra & Nagar Haveli and D&D", "Ladakh", "Lakshadweep", "Puducherry",
]
MMR_AGGREGATES = ["EAG AND ASSAM SUBTOTAL", "SOUTH SUBTOTAL", "Other states", "OTHER SUBTOTAL"]

ALIASES = {
    "INDIA": "India",
    "Himachal Pradesh*": "Himachal Pradesh",
    "Andhra Pradesh*": "Andhra Pradesh",
    "Jammu & Kashmir#": "Jammu & Kashmir",
    "A & N Islands": "Andaman & Nicobar Islands",
    "Dadra & Nagar Haveli and D&D": "Dadra & Nagar Haveli and Daman & Diu",
}

REORG = {
    "Andhra Pradesh": "andhra_pradesh_telangana_2014",
    "Telangana": "andhra_pradesh_telangana_2014",
    "Jammu & Kashmir": "jammu_kashmir_ladakh_2019",
    "Ladakh": "jammu_kashmir_ladakh_2019",
}


def _path(key: str) -> Path:
    return RAW / FILES[key]["name"]


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _valid(key: str) -> bool:
    path = _path(key)
    if not path.exists() or _sha256(path) != FILES[key]["sha256"]:
        return False
    with pdfplumber.open(path) as pdf:
        return len(pdf.pages) == FILES[key]["pages"]


def fetch() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for key, spec in FILES.items():
        if _valid(key):
            continue
        response = requests.get(spec["url"], timeout=600, stream=True)
        response.raise_for_status()
        with _path(key).open("wb") as stream:
            for chunk in response.iter_content(1024 * 1024):
                if chunk:
                    stream.write(chunk)
        assert _valid(key), f"{key}: download failed integrity/page-count check"
    MANIFEST.write_text(json.dumps({
        "access_date": date.today().isoformat(),
        "files": {key: {**spec, "path": str(_path(key).relative_to(catalog.ROOT))}
                  for key, spec in FILES.items()},
    }, indent=2) + "\n")


def _page(key: str, page_number: int, required: str) -> str:
    with pdfplumber.open(_path(key)) as pdf:
        text = pdf.pages[page_number - 1].extract_text() or ""
    assert required in text, f"{key} p.{page_number}: missing {required!r}"
    return text


def _entity_values(block: str, entities: list[str], minimum: int) -> dict[str, list[float]]:
    """Read source rows by their printed entity labels, never by vertical position."""
    rows = {}
    # The four-page MMR bulletin wraps this one publisher aggregate over two lines; join
    # the label, not any value cell.
    block = re.sub(r"EAG AND ASSAM\s*\n\s*SUBTOTAL", "EAG AND ASSAM SUBTOTAL", block)
    lines = [re.sub(r"\s+", " ", line).strip() for line in block.splitlines()]
    # Longer labels first prevents ``India`` from matching a heading beginning ``India
    # and ...`` and protects similarly prefixed entity names.
    labels = sorted(set(entities) | {
        printed for printed, canonical in ALIASES.items() if canonical in entities
    }, key=len, reverse=True)
    for line in lines:
        for printed in labels:
            if not line.startswith(printed + " "):
                continue
            values = [float(v) for v in re.findall(r"(?<![A-Za-z])[-+]?\d+(?:\.\d+)?", line[len(printed):])]
            if len(values) >= minimum:
                entity = ALIASES.get(printed, printed)
                assert entity not in rows, f"duplicate source row for {entity}"
                rows[entity] = values
            break
    return rows


def _geo(entity: str) -> tuple[str, bool, str]:
    if entity == "India":
        return "national", False, "national"
    if entity in MMR_AGGREGATES:
        return "aggregate", False, "publisher_aggregate"
    if entity in REORG:
        return "state_or_ut", False, REORG[entity]
    return "state_or_ut", True, "unaffected"


def _add(rows: list[dict], *, metric: str, entity: str, period: str,
         residence: str, sex: str, value: float, unit: str, report: str,
         table: str, published_change_pct: float | None = None,
         source_geography: str | None = None) -> None:
    entity_type, eligible, boundary = _geo(entity)
    rows.append({
        "metric": metric, "entity": entity, "entity_type": entity_type,
        "period": period, "end_year": 2000 + int(period[-2:]) if "-" in period else int(period),
        "residence": residence, "sex": sex, "value": value, "unit": unit,
        "source_report": report, "source_table": table,
        "published_change_pct": published_change_pct,
        "comparison_eligible": eligible, "boundary_status": boundary,
        "source_geography": source_geography or entity,
    })


def _nine_way(rows: list[dict], parsed: dict[str, list[float]], *, metric: str,
              period: str, report: str, table: str) -> None:
    for entity, values in parsed.items():
        assert len(values) >= 9, f"{table}: {entity} lost a sex/residence cell"
        for i, residence in enumerate(("total", "rural", "urban")):
            for j, sex in enumerate(("total", "male", "female")):
                _add(rows, metric=metric, entity=entity, period=period,
                     residence=residence, sex=sex, value=values[i * 3 + j],
                     unit="per 1,000 live births", report=report, table=table)


def _source_rows() -> list[dict]:
    rows: list[dict] = []

    # Publisher-owned state comparison.
    text = _page("statistical_2024", 176, "Statement 47")
    parsed = _entity_values(text.split("Statement 47", 1)[1],
                            [e for e in BIG_STATES if e != "Telangana"], 9)
    assert len(parsed) == 22 and parsed["India"][:2] == [40.6, 25.4]
    for entity, values in parsed.items():
        legacy = ({"Andhra Pradesh": "Andhra Pradesh including Telangana",
                   "Jammu & Kashmir": "Jammu & Kashmir including Ladakh"}.get(entity, entity))
        for i, residence in enumerate(("total", "rural", "urban")):
            earlier, later, change = values[i * 3:i * 3 + 3]
            for period, value, published_change in (
                    ("2012-14", earlier, None), ("2022-24", later, change)):
                _add(rows, metric="infant_mortality_rate", entity=entity,
                     period=period, residence=residence, sex="total", value=value,
                     unit="per 1,000 live births", report="SRS Statistical Report 2024",
                     table="Statement 47", published_change_pct=published_change,
                     source_geography=legacy)

    text = _page("statistical_2024", 171, "Statement 46")
    block = text.split("Statement 46", 1)[1]
    bigger = _entity_values(block, BIG_STATES, 9)
    assert len(bigger) == 23 and bigger["India"][:3] == [24, 24, 25]
    _nine_way(rows, bigger, metric="infant_mortality_rate", period="2024",
              report="SRS Statistical Report 2024", table="Statement 46")
    smaller = _entity_values(block, SMALL_STATES_UTS, 3)
    assert len(smaller) == 14, "Statement 46 smaller-state/UT rows"
    for entity, values in smaller.items():
        for sex, value in zip(("total", "male", "female"), values[:3]):
            _add(rows, metric="infant_mortality_rate", entity=entity,
                 period="2022-24", residence="total", sex=sex, value=value,
                 unit="per 1,000 live births", report="SRS Statistical Report 2024",
                 table="Statement 46")

    text = _page("statistical_2024", 113, "Statement 24")
    parsed = _entity_values(text.split("Statement 24", 1)[1], BIG_STATES, 3)
    assert len(parsed) == 23 and parsed["India"][:3] == [1.9, 2.1, 1.5]
    for entity, values in parsed.items():
        for residence, value in zip(("total", "rural", "urban"), values[:3]):
            _add(rows, metric="total_fertility_rate", entity=entity, period="2024",
                 residence=residence, sex="total", value=value, unit="births per woman",
                 report="SRS Statistical Report 2024", table="Statement 24")

    for key, page, period, report in (
            ("statistical_2014", 102, "2014", "SRS Statistical Report 2014"),
            ("statistical_2024", 180, "2024", "SRS Statistical Report 2024")):
        text = _page(key, page, "Statement 48")
        parsed = _entity_values(text.split("Statement 48", 1)[1], BIG_STATES, 3)
        assert "India" in parsed
        # The first three cells are NMR; the next three are the printed share of infant
        # deaths.
        for entity, values in parsed.items():
            for residence, value in zip(("total", "rural", "urban"), values[:3]):
                _add(rows, metric="neonatal_mortality_rate", entity=entity,
                     period=period, residence=residence, sex="total", value=value,
                     unit="per 1,000 live births", report=report, table="Statement 48")

    for key, page, period, report in (
            ("statistical_2014", 107, "2014", "SRS Statistical Report 2014"),
            ("statistical_2024", 197, "2024", "SRS Statistical Report 2024")):
        text = _page(key, page, "Statement 53")
        parsed = _entity_values(text.split("Statement 53", 1)[1], BIG_STATES, 9)
        assert len(parsed) == 23
        _nine_way(rows, parsed, metric="under_five_mortality_rate", period=period,
                  report=report, table="Statement 53")

    text = _page("mmr_2022_24", 3, "Table 1")
    mmr_entities = [
        "INDIA", "Assam", "Bihar", "Jharkhand", "Madhya Pradesh", "Chhattisgarh",
        "Odisha", "Rajasthan", "Uttar Pradesh", "Uttarakhand", "Andhra Pradesh",
        "Telangana", "Karnataka", "Kerala", "Tamil Nadu", "Gujarat", "Haryana",
        "Maharashtra", "Punjab", "West Bengal", *MMR_AGGREGATES,
    ]
    parsed = _entity_values(text.split("Table 1", 1)[1], mmr_entities, 1)
    assert parsed["India"][0] == 87 and len(parsed) == len(mmr_entities)
    for entity, values in parsed.items():
        _add(rows, metric="maternal_mortality_ratio", entity=entity,
             period="2022-24", residence="total", sex="total", value=values[0],
             unit="per 100,000 live births", report="SRS MMR Bulletin 2022-24",
             table="Table 1")

    for page, sex, statement in ((14, "total", "Statement 5"), (15, "male", "Statement 6"),
                                 (16, "female", "Statement 7")):
        text = _page("life_2020_24", page, statement)
        table = text[text.rindex("Expectation of life at selected ages"):].replace("India*", "India")
        parsed = _entity_values(table, BIG_STATES, 11)
        assert len(parsed) == 23, f"{statement}: expected India and 22 states"
        for entity, values in parsed.items():
            if entity != "India":
                _add(rows, metric="life_expectancy", entity=entity, period="2020-24",
                     residence="total", sex=sex, value=values[0], unit="years",
                     report="SRS Abridged Life Tables 2020-24", table=statement)

    # Statement 1 prints the national total, male and female estimates first, followed
    # by the rural and urban splits.
    text = _page("life_2020_24", 8, "Statement 1")
    match = re.search(
        r"^2020-24\s+2022\s+((?:\d+(?:\.\d+)?\s+){8}\d+(?:\.\d+)?)$",
        text, re.M,
    )
    assert match, "SRS life tables Statement 1: 2020-24 row not found"
    values = [float(value) for value in match.group(1).split()]
    assert len(values) == 9 and values[:3] == [70.6, 68.7, 72.8]
    for sex, value in zip(("total", "male", "female"), values[:3]):
        _add(rows, metric="life_expectancy", entity="India", period="2020-24",
             residence="total", sex=sex, value=value, unit="years",
             report="SRS Abridged Life Tables 2020-24", table="Statement 1")
    return rows


def tidy() -> None:
    assert all(_valid(key) for key in FILES), "ORGI raw artifacts failed integrity checks"
    state = pd.DataFrame(_source_rows()).drop_duplicates()
    keys = ["metric", "entity", "period", "residence", "sex", "source_table"]
    assert not state.duplicated(keys).any(), "one ORGI source cell must have one value"
    assert not state.value.isna().any(), "missing source markers must never become rows or zeroes"

    comparison = state[state.source_table == "Statement 47"]
    affected = comparison[comparison.boundary_status != "unaffected"]
    assert set(affected.entity) == {"India", "Andhra Pradesh", "Jammu & Kashmir"}
    assert not affected.comparison_eligible.any()
    assert comparison[(comparison.entity == "Andhra Pradesh")].source_geography.eq(
        "Andhra Pradesh including Telangana").all()
    assert comparison[(comparison.entity == "Jammu & Kashmir")].source_geography.eq(
        "Jammu & Kashmir including Ladakh").all()
    STATES.parent.mkdir(parents=True, exist_ok=True)
    state.sort_values(keys).to_parquet(STATES, index=False)

    # Append only directly published national observations.
    base = pd.read_parquet(NATIONAL)
    chosen = [
        ("infant_mortality_rate", "2024", "total", "Statement 46"),
        ("total_fertility_rate", "2024", "total", "Statement 24"),
        ("maternal_mortality_ratio", "2022-24", "total", "Table 1"),
        ("life_expectancy", "2020-24", "total", "Statement 1"),
        ("life_expectancy", "2020-24", "male", "Statement 1"),
        ("life_expectancy", "2020-24", "female", "Statement 1"),
        ("neonatal_mortality_rate", "2014", "total", "Statement 48"),
        ("neonatal_mortality_rate", "2024", "total", "Statement 48"),
        ("under_five_mortality_rate", "2014", "total", "Statement 53"),
        ("under_five_mortality_rate", "2024", "total", "Statement 53"),
    ]
    additions = []
    for metric, period, sex, table in chosen:
        hit = state[(state.metric == metric) & (state.entity == "India")
                    & (state.period == period) & (state.residence == "total")
                    & (state.sex == sex) & (state.source_table == table)]
        assert len(hit) == 1, f"national {metric} {period} {sex} must resolve once"
        row = hit.iloc[0]
        additions.append({"metric": metric, "period": period,
                          "end_year": int(row.end_year), "sex": sex,
                          "value": float(row.value), "unit": row.unit})
    additions = pd.DataFrame(additions)
    add_keys = set(zip(additions.metric, additions.period, additions.sex))
    keep = ~base.apply(lambda r: (r.metric, r.period, r.sex) in add_keys, axis=1)
    combined = pd.concat([base[keep], additions], ignore_index=True)
    assert not combined.duplicated(["metric", "period", "sex"]).any()
    fixed = combined.set_index(["metric", "period", "sex"]).value
    assert fixed.loc[("infant_mortality_rate", "2024", "total")] == 24
    assert fixed.loc[("maternal_mortality_ratio", "2022-24", "total")] == 87
    assert fixed.loc[("life_expectancy", "2020-24", "total")] == 70.6
    assert fixed.loc[("life_expectancy", "2020-24", "male")] == 68.7
    assert fixed.loc[("life_expectancy", "2020-24", "female")] == 72.8
    assert fixed.loc[("under_five_mortality_rate", "2014", "total")] == 45
    assert fixed.loc[("under_five_mortality_rate", "2024", "total")] == 28
    combined.sort_values(["metric", "sex", "end_year"]).to_parquet(NATIONAL, index=False)


def register() -> None:
    manifest = json.loads(MANIFEST.read_text())
    access = manifest["access_date"]
    common = {
        "pillar": "social", "source_class": "large-survey",
        "source": "Office of the Registrar General, Sample Registration System",
        "source_url": "https://censusindia.gov.in/nada/index.php/catalog/47152",
        "access_date": access, "last_updated": "ORGI SRS releases acquired through May 2026",
        "reporting_lag": "Current 2024 estimates released May 2026",
        "revision_policy": "Annual statistical report; rolling MMR bulletin; source vintages retained",
        "evidence_strength": catalog.SOURCE_CLASS_RATINGS["large-survey"],
        "fy_or_cy": "CY", "frequency": "annual", "reconstructed": False,
    }
    catalog.register({
        **common, "series_id": "orgi.srs_primary_vitals",
        "name": "SRS 2024 primary mortality and fertility refresh, with 2014 child-mortality baseline",
        "last_updated": "SRS 2024 and MMR 2022-24; released 20 May 2026",
        "coverage": "national",
        "caveats": [
            "MMR is a rolling three-year window; smaller-state IMR estimates marked by ORGI are also three-year estimates.",
            "Life expectancy has a separate ORGI-primary catalogue record; the RBI route remains its historical spine.",
            "Under-five and neonatal mortality are published as context and are not added to D4's registered five-component rule.",
        ],
        "unit": "per 1,000 live births; per 100,000 live births; births per woman",
    })
    catalog.register({
        **common, "series_id": "orgi.srs_life_expectancy",
        "name": "SRS abridged life expectancy at birth, 2020-24, by sex (all-India)",
        "source_url": "https://censusindia.gov.in/nada/index.php/catalog/47148",
        "last_updated": "SRS Abridged Life Tables 2020-24; released 18 May 2026",
        "reporting_lag": "Five-year window 2020-24 released May 2026",
        "revision_policy": "Successive five-year abridged life-table windows; native window retained",
        "coverage": "national",
        "caveats": [
            "The 2020-24 values are a five-year window, not a single-year estimate; the window overlaps COVID mortality.",
            "The RBI-republished series remains the historical spine; this primary release supplies only the newer endpoint.",
        ],
        "unit": "years",
        "frequency": "annual",
    })
    catalog.register({
        **common, "series_id": "orgi.srs_state_outcomes",
        "name": "SRS state mortality and fertility outcomes, including ORGI's printed IMR period comparison",
        "last_updated": "SRS 2024 and MMR 2022-24; released 20 May 2026",
        "coverage": "state",
        "caveats": [
            "Every printed source row is retained, but comparisons crossing reorganisation exclude Andhra Pradesh/Telangana and Jammu & Kashmir/Ladakh.",
            "No predecessor geography is split, backcast, added or interpolated; measure-specific state panels are retained.",
            "Life expectancy covers the bigger states and is a five-year window, 2020-24, which overlaps COVID-19.",
            "The public state comparison uses ORGI's printed 2012-14 and 2022-24 averages and printed percentage changes, not project-calculated averages.",
        ],
        "unit": "per 1,000 live births; per 100,000 live births; births per woman; years",
    })
