"""Employment and education, from the labour-force survey annual reports."""
from __future__ import annotations

import re

import pandas as pd

from .. import catalog
from .phase5 import FILES, RAW

PARSED = catalog.ROOT / "data/parsed"
TIDY = catalog.ROOT / "data/tidy"

REPORTS = {
    "2017_18": {"md": PARSED / "plfs_2017_2018.md", "pdf": "plfs_2017_18.pdf"},
    "2023_24": {"md": PARSED / "plfs_2023_2024.md", "pdf": "plfs_2023_24.pdf"},
}

# Statement -> the PDF pages (0-indexed) that carry it.
PDF_PAGES = {
    "2017_18": {5: [85], 6: [86, 87], 8: [90], 10: [93], 11: [94], 13: [98], 14: [99],
                15: [100, 101], 16: [102, 103], 18: [106], 19: [107], 20: [108, 109],
                21: [110], 22: [111], 23: [112], 25: [113], 30: [119, 120], 31: [120],
                32: [121], 33: [122], 40: [128], 46: [132], 47: [133]},
    "2023_24": {2: [35, 36], 4: [38], 5: [39, 40], 6: [41, 42], 7: [43], 8: [44],
                9: [45, 46], 10: [46], 11: [47], 12: [47], 14: [49], 15: [50], 16: [51],
                17: [52], 18: [53], 19: [54], 20: [55], 21: [56], 22: [57]},
}

# Survey round -> (instrument, end year).
ROUNDS = {
    "1972-73": ("NSS-EUS", 1973), "1977-78": ("NSS-EUS", 1978), "1983": ("NSS-EUS", 1983),
    "1987-88": ("NSS-EUS", 1988), "1993-94": ("NSS-EUS", 1994), "1999-2000": ("NSS-EUS", 2000),
    "2004-05": ("NSS-EUS", 2005), "2009-10": ("NSS-EUS", 2010), "2011-12": ("NSS-EUS", 2012),
    "2017-18": ("PLFS", 2018), "2021-22": ("PLFS", 2022), "2022-23": ("PLFS", 2023),
    "2023-24": ("PLFS", 2024),
}

# A statement whose number the report omits from the page itself, and which the
# transcription therefore could not label.
UNTITLED = {"2017_18": 30, "2023_24": 0}

# The column shape most statements share: three sectors x three sexes.
SECTOR_SEX_9 = [("rural", "male"), ("rural", "female"), ("rural", "person"),
                ("urban", "male"), ("urban", "female"), ("urban", "person"),
                ("rural+urban", "male"), ("rural+urban", "female"), ("rural+urban", "person")]
# The 2017-18 earnings statements publish rural and urban only.
SECTOR_SEX_6 = SECTOR_SEX_9[:6]


def _round_of(text: str) -> str | None:
    """The survey round named in a heading or row label, in canonical form."""
    clean = text.replace("–", "-").replace("—", "-")
    if re.search(r"1999\s*-\s*2000", clean):
        return "1999-2000"
    m = re.search(r"(19|20)(\d{2})\s*-\s*(\d{2})", clean)
    if m:
        label = f"{m.group(1)}{m.group(2)}-{m.group(3)}"
        return label if label in ROUNDS else None
    if re.search(r"\b1983\b", clean):
        return "1983"
    return None


def _cells(line: str) -> list[str]:
    return [c.replace("**", "").strip() for c in line.strip().strip("|").split("|")]


def _num(cell: str) -> float | None:
    clean = cell.replace(",", "").replace("*", "").strip()
    return float(clean) if re.fullmatch(r"-?\d+(?:\.\d+)?", clean) else None


def _blocks(report: str) -> list[dict]:
    """Split a transcription into (statement, subheading, header, rows) blocks."""
    out: list[dict] = []
    statement = None
    subheading = ""
    header: list[str] | None = None
    rows: list[list[str]] = []

    def flush():
        nonlocal header, rows
        if header and rows and statement is not None:
            out.append({"statement": statement, "subheading": subheading,
                        "header": header, "rows": rows})
        header, rows = None, []

    for raw in REPORTS[report]["md"].read_text().splitlines():
        line = raw.strip()
        m = re.match(r"#+\s*Statement (\d+)", line)
        if m:
            flush()
            statement, subheading = int(m.group(1)), ""
            continue
        if line.startswith("#"):
            flush()
            subheading = re.sub(r"^#+\s*", "", line)
            # The 2017-18 report prints this statement's table without its number on the
            # page, so the transcription could not label it.
            if "statement number" in subheading.lower() and "missing" in subheading.lower():
                statement = UNTITLED[report]
            continue
        if line.startswith("|"):
            cells = _cells(line)
            if set("".join(cells)) <= set("-: "):      # the markdown rule row
                continue
            if header is None:
                header = cells
            else:
                rows.append(cells)
            continue
        # A blank line ends a table.
        flush()
    flush()
    return out


def _find(report: str, statement: int, subheading: str | None = None) -> list[dict]:
    blocks = [b for b in _blocks(report) if b["statement"] == statement]
    if subheading is not None:
        blocks = [b for b in blocks if subheading.lower() in b["subheading"].lower()]
    if not blocks:
        raise LookupError(f"{report} statement {statement} ({subheading}) not found")
    return blocks


def _row(report: str, statement: int, metric: str, unit: str, **fields) -> dict:
    return {"metric": metric, "unit": unit, "report": report, "statement": statement,
            "source_ref": REPORTS[report]["pdf"], "acquisition_status": "acquired", **fields}


def _emit(rows: list[dict], report: str, statement: int, metric: str, unit: str,
          round_label: str, mapping: list[tuple[str, str]], cells: list[str],
          category: str = "all", **extra) -> None:
    """One observation per numeric cell. A cell the publisher did not derive is
    absent rather than zero — S10's 1972-73 row is the live case.
    """
    instrument, end_year = ROUNDS[round_label]
    values = [c for c in cells]
    for (sector, sex), cell in zip(mapping, values):
        value = _num(cell)
        if value is None:
            continue
        rows.append(_row(report, statement, metric, unit, round=round_label,
                         instrument=instrument, round_end_year=end_year,
                         sector=sector, sex=sex, category=category, value=value, **extra))


AGE_BANDS = {"15-29": "15-29", "15 years and above": "15+", "all ages": "all ages"}


def _age_band(label: str) -> str | None:
    clean = label.replace("–", "-").lower()
    if "15-29" in clean:
        return "15-29"
    if "15 years and above" in clean:
        return "15+"
    if "all ages" in clean:
        return "all ages"
    return None


def _by_age_group(rows: list[dict], report: str, statement: int, metric: str) -> None:
    """S8/S11 (2017-18) and S2/S4 (2023-24): rounds as in-table headers, then one row
    per age band across the nine sector/sex columns.
    """
    for block in _find(report, statement):
        current = None
        for cells in block["rows"]:
            label, values = cells[0], cells[1:]
            round_label = _round_of(label)
            if round_label and not any(_num(v) is not None for v in values):
                current = round_label
                continue
            band = _age_band(label)
            if band and current:
                _emit(rows, report, statement, metric, "%", current, SECTOR_SEX_9,
                      values, category=band)


def participation() -> pd.DataFrame:
    rows: list[dict] = []
    _by_age_group(rows, "2017_18", 8, "lfpr")
    _by_age_group(rows, "2017_18", 11, "wpr")
    _by_age_group(rows, "2023_24", 2, "lfpr")
    _by_age_group(rows, "2023_24", 4, "wpr")

    # S10: WPR (all ages) back to the 27th round of 1972-73 — the longest run either
    # report publishes.
    for block in _find("2017_18", 10):
        for cells in block["rows"]:
            round_label = _round_of(cells[0])
            if round_label:
                _emit(rows, "2017_18", 10, "wpr", "%", round_label, SECTOR_SEX_9,
                      cells[1:], category="all ages")
    return pd.DataFrame(rows)


def unemployment() -> pd.DataFrame:
    rows: list[dict] = []

    # S31 (2017-18): usual status and CWS back to 1972-73, rural/urban x male/female.
    s31 = [("rural", "male", "usual"), ("rural", "male", "cws"),
           ("rural", "female", "usual"), ("rural", "female", "cws"),
           ("urban", "male", "usual"), ("urban", "male", "cws"),
           ("urban", "female", "usual"), ("urban", "female", "cws")]
    for block in _find("2017_18", 31):
        for cells in block["rows"]:
            round_label = _round_of(cells[0])
            if not round_label:
                continue
            instrument, end_year = ROUNDS[round_label]
            for (sector, sex, status), cell in zip(s31, cells[1:]):
                value = _num(cell)
                if value is None:
                    continue
                rows.append(_row("2017_18", 31, "unemployment_rate", "%",
                                 round=round_label, instrument=instrument,
                                 round_end_year=end_year, sector=sector, sex=sex,
                                 category="all ages", status=status, value=value))

    # S30 (2017-18) and S14 (2023-24): the unemployment rate and, beside it, the
    # unemployed as a share of the whole population.
    def ur_pu(report: str, statement: int, round_label: str, block: dict) -> None:
        instrument, end_year = ROUNDS[round_label]
        for cells in block["rows"]:
            label = cells[0].lower()
            sector = ("rural+urban" if "rural + urban" in label or "rural+urban" in label
                      else "rural" if "rural" in label else "urban" if "urban" in label else None)
            status = "cws" if "cws" in label or "weekly" in label else "usual"
            if sector is None:
                continue
            pairs = list(zip(["male", "female", "person"],
                             [(cells[1], cells[2]), (cells[3], cells[4]), (cells[5], cells[6])]))
            for sex, (ur, pu) in pairs:
                for metric, cell in (("unemployment_rate", ur), ("unemployed_share_of_population", pu)):
                    value = _num(cell)
                    if value is None:
                        continue
                    rows.append(_row(report, statement, metric, "%", round=round_label,
                                     instrument=instrument, round_end_year=end_year,
                                     sector=sector, sex=sex, category="all ages",
                                     status=status, value=value))

    # Statement 30 is the block the report prints without its number; `_blocks` labels
    # it (see UNTITLED).
    for block in _find("2017_18", 30):
        ur_pu("2017_18", 30, "2017-18", block)
    for block in _find("2023_24", 14):
        round_label = _round_of(block["subheading"])
        if round_label:
            ur_pu("2023_24", 14, round_label, block)

    # Unemployment by educational attainment, age 15+. S32 (2017-18) holds four rounds
    # in two tables; S15 (2023-24) holds three rounds in three tables.
    s32_rural = [("rural", "male", r) for r in ("2004-05", "2009-10", "2011-12", "2017-18")] + \
                [("rural", "female", r) for r in ("2004-05", "2009-10", "2011-12", "2017-18")]
    s32_urban = [("urban", "male", r) for r in ("2004-05", "2009-10", "2011-12", "2017-18")] + \
                [("urban", "female", r) for r in ("2004-05", "2009-10", "2011-12", "2017-18")]
    for block in _find("2017_18", 32):
        mapping = s32_rural if "rural" in " ".join(block["header"]).lower() else s32_urban
        for cells in block["rows"]:
            level = _education_level(cells[0])
            if not level:
                continue
            for (sector, sex, round_label), cell in zip(mapping, cells[1:]):
                value = _num(cell)
                if value is None:
                    continue
                instrument, end_year = ROUNDS[round_label]
                rows.append(_row("2017_18", 32, "unemployment_rate", "%", round=round_label,
                                 instrument=instrument, round_end_year=end_year,
                                 sector=sector, sex=sex, category=level, status="usual",
                                 age_band="15+", value=value))
    for block in _find("2023_24", 15):
        round_label = _round_of(block["subheading"])
        if not round_label:
            continue
        for cells in block["rows"]:
            level = _education_level(cells[0])
            if not level:
                continue
            _emit(rows, "2023_24", 15, "unemployment_rate", "%", round_label, SECTOR_SEX_9,
                  cells[1:], category=level, status="usual", age_band="15+")

    # Youth (15-29) unemployment: S33 (four rounds) and S16 (three rounds).
    for block in _find("2017_18", 33):
        order = ["2004-05", "2009-10", "2011-12", "2017-18"]
        for cells in block["rows"]:
            label = cells[0].lower()
            sector = "rural" if "rural" in label else "urban" if "urban" in label else None
            # "female" contains "male": the wider match must be tested first.
            sex = "female" if "female" in label else "male" if "male" in label else None
            if not (sector and sex):
                continue
            for round_label, cell in zip(order, cells[1:]):
                value = _num(cell)
                if value is None:
                    continue
                instrument, end_year = ROUNDS[round_label]
                rows.append(_row("2017_18", 33, "unemployment_rate", "%", round=round_label,
                                 instrument=instrument, round_end_year=end_year,
                                 sector=sector, sex=sex, category="15-29", status="usual",
                                 value=value))
    for block in _find("2023_24", 16):
        order = [(r, s) for r in ("2023-24", "2022-23", "2021-22")
                 for s in ("male", "female", "person")]
        for cells in block["rows"]:
            label = cells[0].lower()
            sector = ("rural+urban" if "rural + urban" in label else
                      "rural" if "rural" in label else "urban" if "urban" in label else None)
            if sector is None:
                continue
            for (round_label, sex), cell in zip(order, cells[1:]):
                value = _num(cell)
                if value is None:
                    continue
                instrument, end_year = ROUNDS[round_label]
                rows.append(_row("2023_24", 16, "unemployment_rate", "%", round=round_label,
                                 instrument=instrument, round_end_year=end_year,
                                 sector=sector, sex=sex, category="15-29", status="usual",
                                 value=value))
    return pd.DataFrame(rows)


# Job quality: what kind of work, and on what terms

STATUS_5 = ["own_account_and_employer", "helper_in_household_enterprise", "self_employed",
            "regular_wage_salaried", "casual_labour", "all"]


def _sector_sex(label: str) -> tuple[str, str] | None:
    clean = label.lower().replace("–", "-")
    sector = ("rural+urban" if "rural + urban" in clean or "rural+urban" in clean
              else "rural" if "rural" in clean else "urban" if "urban" in clean else None)
    # "female" contains "male", so it has to be tested first.
    sex = ("person" if "person" in clean else "female" if "female" in clean
           else "male" if "male" in clean else None)
    return (sector, sex) if sector and sex else None


def job_quality() -> pd.DataFrame:
    rows: list[dict] = []

    # Status in employment, five categories. S14 gives 2017-18; S6 gives the three
    # latest PLFS rounds.
    for block in _find("2017_18", 14):
        for cells in block["rows"]:
            pair = _sector_sex(cells[0])
            if not pair:
                continue
            sector, sex = pair
            for status, cell in zip(STATUS_5, cells[1:]):
                value = _num(cell)
                if value is None or status == "all":
                    continue
                instrument, end_year = ROUNDS["2017-18"]
                rows.append(_row("2017_18", 14, "employment_status_share", "% of workers",
                                 round="2017-18", instrument=instrument, round_end_year=end_year,
                                 sector=sector, sex=sex, category=status, value=value))
    for block in _find("2023_24", 6):
        round_label = _round_of(block["subheading"])
        if not round_label:
            continue
        for cells in block["rows"]:
            pair = _sector_sex(cells[0])
            if not pair:
                continue
            sector, sex = pair
            for status, cell in zip(STATUS_5, cells[1:]):
                value = _num(cell)
                if value is None or status == "all":
                    continue
                instrument, end_year = ROUNDS[round_label]
                rows.append(_row("2023_24", 6, "employment_status_share", "% of workers",
                                 round=round_label, instrument=instrument,
                                 round_end_year=end_year, sector=sector, sex=sex,
                                 category=status, value=value))

    # S15: the same composition on three categories, back to 1983.
    s15 = [("male", "self_employed"), ("male", "regular_wage_salaried"), ("male", "casual_labour"),
           ("female", "self_employed"), ("female", "regular_wage_salaried"),
           ("female", "casual_labour")]
    for block in _find("2017_18", 15):
        sector = "rural" if "rural" in block["subheading"].lower() else "urban"
        for cells in block["rows"]:
            round_label = _round_of(cells[0])
            if not round_label:
                continue
            instrument, end_year = ROUNDS[round_label]
            for (sex, status), cell in zip(s15, cells[1:]):
                value = _num(cell)
                if value is None:
                    continue
                rows.append(_row("2017_18", 15, "employment_status_share", "% of workers",
                                 round=round_label, instrument=instrument,
                                 round_end_year=end_year, sector=sector, sex=sex,
                                 category=status, value=value))

    # Conditions of employment among regular wage/salaried employees in non-agriculture:
    # no written contract, no paid leave, no social security.
    for statement, metric in ((19, "no_written_contract"), (20, "no_paid_leave"),
                              (21, "no_social_security")):
        for block in _find("2017_18", statement):
            for cells in block["rows"]:
                round_label = _round_of(cells[0])
                if not round_label:
                    continue
                _emit(rows, "2017_18", statement, "employment_condition", "% of regular employees",
                      round_label, SECTOR_SEX_9, cells[1:], category=metric)
    conditions = {"contract": "no_written_contract", "paid leave": "no_paid_leave",
                  "social-security": "no_social_security"}
    for block in _find("2023_24", 9):
        metric = next((v for k, v in conditions.items() if k in block["subheading"].lower()), None)
        if metric is None:
            continue
        order = ["2023-24", "2022-23", "2021-22"]
        for cells in block["rows"]:
            pair = _sector_sex(cells[0])
            if not pair:
                continue
            sector, sex = pair
            for round_label, cell in zip(order, cells[1:]):
                value = _num(cell)
                if value is None:
                    continue
                instrument, end_year = ROUNDS[round_label]
                rows.append(_row("2023_24", 9, "employment_condition", "% of regular employees",
                                 round=round_label, instrument=instrument,
                                 round_end_year=end_year, sector=sector, sex=sex,
                                 category=metric, value=value))

    # Workers in proprietary and partnership enterprises — the survey's own measure of
    # the informal sector.
    for block in _find("2017_18", 18):
        order = ["2004-05", "2009-10", "2011-12", "2017-18"]
        for cells in block["rows"]:
            pair = _sector_sex(cells[0])
            if not pair:
                continue
            sector, sex = pair
            for round_label, cell in zip(order, cells[1:]):
                value = _num(cell)
                if value is None:
                    continue
                instrument, end_year = ROUNDS[round_label]
                rows.append(_row("2017_18", 18, "proprietary_partnership_share",
                                 "% of non-agricultural workers", round=round_label,
                                 instrument=instrument, round_end_year=end_year,
                                 sector=sector, sex=sex, category="all", value=value))
    for block in _find("2023_24", 8):
        order = ["2023-24", "2022-23", "2021-22"]
        current_sector = None
        for cells in block["rows"]:
            label = " ".join(cells[:2]).lower()
            if "rural + urban" in label:
                current_sector = "rural+urban"
            elif "rural" in label:
                current_sector = "rural"
            elif "urban" in label:
                current_sector = "urban"
            sex = ("person" if "person" in label else "female" if "female" in label
                   else "male" if "male" in label else None)
            if not (current_sector and sex):
                continue
            values = [c for c in cells[1:] if _num(c) is not None]
            for round_label, cell in zip(order, values):
                instrument, end_year = ROUNDS[round_label]
                rows.append(_row("2023_24", 8, "proprietary_partnership_share",
                                 "% of non-agricultural workers", round=round_label,
                                 instrument=instrument, round_end_year=end_year,
                                 sector=current_sector, sex=sex, category="all",
                                 value=_num(cell)))
    return pd.DataFrame(rows)


# Where the work is: broad industry division

INDUSTRIES = {
    "agriculture": "agriculture", "mining": "mining_quarrying",
    "manufacturing": "manufacturing", "electricity": "electricity_water",
    "construction": "construction", "trade": "trade_hotel_restaurant",
    "transport": "transport_storage_communications", "other services": "other_services",
}


def _industry(label: str) -> str | None:
    clean = label.lower()
    return next((v for k, v in INDUSTRIES.items() if clean.startswith(k)), None)


def industry() -> pd.DataFrame:
    rows: list[dict] = []
    # S16 (2017-18): one row per industry x sector x sex, nine survey columns running
    # back to 1977-78 — the structural-transformation record.
    order_16 = ["1977-78", "1983", "1987-88", "1993-94", "1999-2000",
                "2004-05", "2009-10", "2011-12", "2017-18"]
    for block in _find("2017_18", 16):
        for cells in block["rows"]:
            label = cells[0]
            division = _industry(label)
            pair = _sector_sex(label.split(":")[-1] if ":" in label else "")
            if not (division and pair):
                continue
            sector, sex = pair
            for round_label, cell in zip(order_16, cells[1:]):
                value = _num(cell)
                if value is None:
                    continue
                instrument, end_year = ROUNDS[round_label]
                rows.append(_row("2017_18", 16, "industry_share", "% of workers",
                                 round=round_label, instrument=instrument,
                                 round_end_year=end_year, sector=sector, sex=sex,
                                 category=division, value=value))
    # S7 (2023-24): one sub-table per round, nine sector/sex columns.
    for block in _find("2023_24", 7):
        round_label = _round_of(block["subheading"])
        if not round_label:
            continue
        for cells in block["rows"]:
            division = _industry(cells[0])
            if not division:
                continue
            _emit(rows, "2023_24", 7, "industry_share", "% of workers", round_label,
                  SECTOR_SEX_9, cells[1:], category=division)
    return pd.DataFrame(rows)


EDUCATION_LEVELS = {
    "not literate": "not_literate",
    "literate and up to primary": "literate_up_to_primary",
    "middle": "middle",
    "secondary and above": "secondary_and_above",
    "secondary": "secondary",
    "higher secondary": "higher_secondary",
    "diploma": "diploma_certificate",
    "graduate": "graduate",
    "postgraduate and above": "postgraduate_and_above",
    "all": "all",
}


def _education_level(label: str) -> str | None:
    clean = label.lower().strip()
    if clean.startswith("all"):
        return None
    for key in sorted(EDUCATION_LEVELS, key=len, reverse=True):
        if clean.startswith(key):
            return EDUCATION_LEVELS[key]
    return None


def education() -> pd.DataFrame:
    rows: list[dict] = []

    # S5: literacy among persons aged 7 and above, four rounds.
    for block in _find("2017_18", 5):
        current = None
        for cells in block["rows"]:
            round_label = _round_of(cells[0])
            if round_label:
                current = round_label
            sex_cell = cells[1].lower() if len(cells) > 1 else ""
            sex = ("person" if "person" in sex_cell else "female" if "female" in sex_cell
                   else "male" if "male" in sex_cell else None)
            if not (current and sex):
                continue
            for sector, cell in zip(["rural", "urban", "rural+urban"], cells[2:]):
                value = _num(cell)
                if value is None:
                    continue
                instrument, end_year = ROUNDS[current]
                rows.append(_row("2017_18", 5, "literacy_rate", "% of persons aged 7+",
                                 round=current, instrument=instrument, round_end_year=end_year,
                                 sector=sector, sex=sex, category="all", age_band="7+",
                                 value=value))

    # S6: how the adult population itself is distributed across educational levels, four
    # rounds, for 15-29 and for 15+.
    for block in _find("2017_18", 6):
        age_band = "15-29" if "15-29" in block["subheading"].replace("–", "-") else "15+"
        levels = ["not_literate", "literate_up_to_primary", "middle", "secondary_and_above"]
        current_group = None
        for cells in block["rows"]:
            pair = _sector_sex(cells[0])
            if pair:
                current_group = pair
            round_label = _round_of(cells[1]) if len(cells) > 1 else None
            if not (current_group and round_label):
                continue
            sector, sex = current_group
            instrument, end_year = ROUNDS[round_label]
            for level, cell in zip(levels, cells[2:]):
                value = _num(cell)
                if value is None:
                    continue
                rows.append(_row("2017_18", 6, "education_level_share", "% of persons",
                                 round=round_label, instrument=instrument,
                                 round_end_year=end_year, sector=sector, sex=sex,
                                 category=level, age_band=age_band, value=value))

    # Employment rate at each level of education (15+): S13 for 2017-18, S5 for 2023-24.
    levels_10 = ["not_literate", "literate_up_to_primary", "middle", "secondary",
                 "higher_secondary", "diploma_certificate", "graduate",
                 "postgraduate_and_above", "secondary_and_above", "all"]
    for report, statement, round_label in (("2017_18", 13, "2017-18"), ("2023_24", 5, "2023-24")):
        for block in _find(report, statement):
            for cells in block["rows"]:
                pair = _sector_sex(cells[0])
                if not pair:
                    continue
                sector, sex = pair
                instrument, end_year = ROUNDS[round_label]
                for level, cell in zip(levels_10, cells[1:]):
                    value = _num(cell)
                    if value is None:
                        continue
                    rows.append(_row(report, statement, "wpr_by_education", "%",
                                     round=round_label, instrument=instrument,
                                     round_end_year=end_year, sector=sector, sex=sex,
                                     category=level, age_band="15+", value=value))
    return pd.DataFrame(rows)


QUARTERS = {
    "july-september 2017": "2017Q3", "october-december 2017": "2017Q4",
    "january-march 2018": "2018Q1", "april-june 2018": "2018Q2",
    "july-september 2023": "2023Q3", "october-december 2023": "2023Q4",
    "january-march 2024": "2024Q1", "april-june 2024": "2024Q2",
}


def _quarter(label: str) -> str | None:
    clean = re.sub(r"\s+", " ", label.lower().replace("–", "-")).strip()
    return QUARTERS.get(clean)


def earnings() -> pd.DataFrame:
    """Earnings by employment type and sex, quarterly."""
    rows: list[dict] = []
    plan = [("2017_18", 22, "regular_wage_monthly", "₹ per month", SECTOR_SEX_6, "2017-18"),
            ("2017_18", 23, "casual_daily", "₹ per day", SECTOR_SEX_6, "2017-18"),
            ("2017_18", 25, "self_employment_monthly", "₹ per 30 days", SECTOR_SEX_6, "2017-18"),
            ("2023_24", 10, "regular_wage_monthly", "₹ per month", SECTOR_SEX_9, "2023-24"),
            ("2023_24", 11, "casual_daily", "₹ per day", SECTOR_SEX_9, "2023-24"),
            ("2023_24", 12, "self_employment_monthly", "₹ per 30 days", SECTOR_SEX_9, "2023-24")]
    for report, statement, metric, unit, mapping, round_label in plan:
        for block in _find(report, statement):
            for cells in block["rows"]:
                quarter = _quarter(cells[0])
                if not quarter:
                    continue
                instrument, end_year = ROUNDS[round_label]
                for (sector, sex), cell in zip(mapping, cells[1:]):
                    value = _num(cell)
                    if value is None:
                        continue
                    rows.append(_row(report, statement, metric, unit, round=round_label,
                                     instrument=instrument, round_end_year=end_year,
                                     sector=sector, sex=sex, category="all",
                                     quarter=quarter, value=value))
    return pd.DataFrame(rows)


# The publisher's own group labels, slugged.
SOCIAL_GROUPS = {
    "scheduled tribe": "scheduled_tribe",
    "scheduled caste": "scheduled_caste",
    "other backward classes": "other_backward_classes",
    "others": "others",
}
RELIGIOUS_GROUPS = {
    "hinduism": "hinduism", "islam": "islam",
    "christianity": "christianity", "sikhism": "sikhism",
}
# "All, including not reported" (S40/S46), "All social groups" (S17-S19) and "All
# religious groups" (S20-S22) are the same thing under three printed names.
_ALL_ROW = "all"


def _group(label: str, groups: dict[str, str]) -> str | None:
    """The group a row label names, or None if the row is not a group row."""
    clean = re.sub(r"[^a-z ]+", "", label.lower()).strip()
    if clean.startswith("all"):
        return _ALL_ROW
    return groups.get(clean)


def social_groups() -> pd.DataFrame:
    """Labour-market outcomes and population shares by social and religious group."""
    rows: list[dict] = []

    # S47 (2017-18) and S17-S22 (2023-24): a rate, by group, across the nine sector/sex
    # columns.
    rate_plan = [
        ("2017_18", 47, "lfpr", RELIGIOUS_GROUPS, "religious", "2017-18"),
        ("2023_24", 17, "lfpr", SOCIAL_GROUPS, "social", None),
        ("2023_24", 18, "wpr", SOCIAL_GROUPS, "social", None),
        ("2023_24", 19, "unemployment_rate", SOCIAL_GROUPS, "social", None),
        ("2023_24", 20, "lfpr", RELIGIOUS_GROUPS, "religious", None),
        ("2023_24", 21, "wpr", RELIGIOUS_GROUPS, "religious", None),
        ("2023_24", 22, "unemployment_rate", RELIGIOUS_GROUPS, "religious", None),
    ]
    for report, statement, metric, groups, group_type, fixed_round in rate_plan:
        for block in _find(report, statement):
            round_label = fixed_round or _round_of(block["subheading"])
            if not round_label:
                continue
            for cells in block["rows"]:
                group = _group(cells[0], groups)
                if group is None:
                    continue
                _emit(rows, report, statement, metric, "%", round_label,
                      SECTOR_SEX_9, cells[1:], group_type=group_type, group=group)

    # S40 (2017-18): the social-group composition of the population, four rounds wide
    # and three sector blocks deep.
    s40_rounds = ["2004-05", "2009-10", "2011-12", "2017-18"]
    s40_columns = [(sex, rnd) for sex in ("male", "female", "person") for rnd in s40_rounds]
    for block in _find("2017_18", 40):
        head = block["subheading"].lower()
        sector = ("rural+urban" if "combined" in head or "rural and urban" in head
                  else "rural" if "rural" in head else "urban" if "urban" in head else None)
        if sector is None:
            continue
        for cells in block["rows"]:
            group = _group(cells[0], SOCIAL_GROUPS)
            if group is None:
                continue
            for (sex, round_label), cell in zip(s40_columns, cells[1:]):
                value = _num(cell)
                if value is None:
                    continue
                instrument, end_year = ROUNDS[round_label]
                rows.append(_row("2017_18", 40, "population_share", "% of persons",
                                 round=round_label, instrument=instrument,
                                 round_end_year=end_year, sector=sector, sex=sex,
                                 category="all", group_type="social", group=group,
                                 value=value))

    # S46 (2017-18): the religious-group composition.
    religions = list(RELIGIOUS_GROUPS.values()) + [_ALL_ROW]
    for block in _find("2017_18", 46):
        for cells in block["rows"]:
            label = cells[0].lower()
            sector = ("rural+urban" if "rural + urban" in label else
                      "rural" if "rural" in label else "urban" if "urban" in label else None)
            round_label = _round_of(label)
            if not (sector and round_label):
                continue
            instrument, end_year = ROUNDS[round_label]
            for group, cell in zip(religions, cells[1:]):
                value = _num(cell)
                if value is None:
                    continue
                rows.append(_row("2017_18", 46, "population_share", "% of persons",
                                 round=round_label, instrument=instrument,
                                 round_end_year=end_year, sector=sector, sex="person",
                                 category="all", group_type="religious", group=group,
                                 value=value))
    return pd.DataFrame(rows)


def _page_text(pdf: str, pages: list[int]) -> str:
    """Page text with footnote markers removed and whitespace collapsed."""
    import pdfplumber
    with pdfplumber.open(RAW / pdf) as doc:
        text = "\n".join(doc.pages[i].extract_text() or "" for i in pages)
    return " " + re.sub(r"\s+", " ", text.replace("*", " ")) + " "


def _fmt(value: float) -> list[str]:
    """How the report prints a value. Rupee figures carry thousands separators in the
    PDF; rates are printed to one decimal.
    """
    if float(value).is_integer() and abs(value) >= 1000:
        return [f"{int(value):,}", str(int(value))]
    if float(value).is_integer():
        return [str(int(value)), f"{value:.1f}"]
    return [f"{value:g}"]


PARENTHESISED = {("2017_18", 25), ("2017_18", 30), ("2023_24", 14)}


def verify(report: str) -> int:
    """Check the transcription against the primary artifact, row by row."""
    pages_for = PDF_PAGES[report]
    cache: dict[tuple[int, ...], str] = {}
    checked = 0
    for block in _blocks(report):
        statement = block["statement"]
        if statement not in pages_for:
            continue
        key = tuple(pages_for[statement])
        if key not in cache:
            cache[key] = _page_text(REPORTS[report]["pdf"], list(key))
        page = cache[key]
        for cells in block["rows"]:
            printed = [cell.replace("**", "").replace("*", "").replace(",", "").strip()
                       for cell in cells if _num(cell) is not None]
            if len(printed) < 3:
                continue
            checked += 1
            if f" {' '.join(printed)} " in page:
                continue
            if (report, statement) in PARENTHESISED:
                # The rate and the population share are printed on two separate lines,
                # the second bracketed, so this row cannot be one run.
                if all(f" {v} " in page or f"({v})" in page for v in printed):
                    continue
            raise ValueError(
                f"{report} statement {statement}: the transcribed row "
                f"{' '.join(printed)} is not on PDF page(s) {list(key)} in that order — "
                f"the transcription disagrees with the primary artifact")
    if not checked:
        raise ValueError(f"{report}: verified no rows")
    return checked


KEY = ["metric", "round", "sector", "sex", "category", "status", "age_band", "quarter",
       "group_type", "group"]


def _check(name: str, frame: pd.DataFrame) -> pd.DataFrame:
    """Reject a table whose key describes two different values."""
    key = [c for c in KEY if c in frame.columns]
    conflicts = frame.groupby(key, dropna=False).value.nunique()
    conflicts = conflicts[conflicts > 1]
    if len(conflicts):
        sample = conflicts.head(5).index.tolist()
        raise ValueError(
            f"{name}: {len(conflicts)} keys carry conflicting values — this is a parsing "
            f"fault, not a source disagreement. First: {sample}")
    return frame.sort_values("statement").drop_duplicates(subset=key, keep="first")


TABLES = {
    "plfs_participation": participation,
    "plfs_unemployment": unemployment,
    "plfs_job_quality": job_quality,
    "plfs_industry": industry,
    "plfs_education": education,
    "plfs_earnings": earnings,
    "plfs_social_groups": social_groups,
}

COLUMNS = ["metric", "round", "instrument", "round_end_year", "sector", "sex",
           "category", "value", "unit", "report", "statement", "source_ref",
           "acquisition_status"]


def fetch() -> None:
    """It checks what it depends on is present."""
    missing = [spec["pdf"] for spec in REPORTS.values() if not (RAW / spec["pdf"]).exists()]
    missing += [str(spec["md"]) for spec in REPORTS.values() if not spec["md"].exists()]
    if missing:
        raise FileNotFoundError("PLFS summary inputs missing: " + ", ".join(missing))


def tidy() -> None:
    for report in REPORTS:
        print(f"  {report}: {verify(report)} transcribed rows match the PDF")
    for name, build in TABLES.items():
        frame = build()
        if frame.empty:
            raise ValueError(f"{name}: parsed no rows")
        frame = _check(name, frame)
        extra = [c for c in frame.columns if c not in COLUMNS]
        frame = frame[COLUMNS + sorted(extra)]
        frame.to_parquet(TIDY / f"{name}.parquet", index=False)
        print(f"  {name}: {len(frame)} observations written")


COMPARABILITY = (
    "MoSPI publishes the NSS quinquennial rounds and PLFS in one statement, but each carries "
    "the publisher's note that the figures must be read with its explanatory note on "
    "comparability: PLFS is a different instrument from the NSS Employment-Unemployment rounds "
    "it succeeded, with a different sampling design, questionnaire and periodicity. The break is "
    "large — rural male unemployment in usual status reads 1.7% in 2011-12 and 5.8% in 2017-18. "
    "Every row records its instrument so the two are never drawn as one continuous series."
)
NO_RULE = (
    "Held as evidence and read by no registered rule; it enters no verdict, "
    "confidence rating, headline value or counter-metric."
)
SCORING = (
    "This series is load-bearing: participation is read by E5, while job "
    "quality is read by E11 and E12."
)


def register() -> None:
    common = {
        "pillar": "economy", "source": "MoSPI Periodic Labour Force Survey",
        "source_class": "large-survey", "evidence_strength": 5,
        "source_url": FILES["plfs_2023_24.pdf"], "access_date": "2026-08-01",
        "last_updated": "Annual Report PLFS 2023-24 (September 2024) and PLFS 2017-18 (May 2019)",
        "reporting_lag": "~3 months after the June survey year ends",
        "coverage": "national", "revision_policy": "Not revised; each round is published once",
        "fy_or_cy": "FY", "frequency": "survey-round", "reconstructed": False,
    }
    entries = [
        ("mospi.plfs_participation",
         "PLFS/NSS labour-force participation and worker-population ratios by age band, sector and sex (2004-05 to 2023-24; WPR to 1972-73)",
         "%", [COMPARABILITY, SCORING,
               "Age bands are the publisher's own (15-29, 15+, all ages) and are not re-derived."]),
        ("mospi.plfs_unemployment",
         "PLFS/NSS unemployment rates by status, education level and youth band (1972-73 to 2023-24)",
         "%", [COMPARABILITY, NO_RULE,
               "Usual status and current weekly status are different measures of the same "
               "population and are stored separately; they are never averaged or substituted.",
               "The unemployed as a share of population is published alongside the rate and is "
               "carried with it: a falling rate with a falling participation rate is not more work."]),
        ("mospi.plfs_job_quality",
         "PLFS/NSS status in employment, conditions of employment and informal-sector share (1983 to 2023-24)",
         "% of workers", [COMPARABILITY, SCORING,
               "Conditions of employment cover regular wage/salaried employees in the "
               "non-agriculture sector only — not the self-employed or casual labour, who are "
               "the majority of workers and for whom the survey asks no equivalent question."]),
        ("mospi.plfs_industry",
         "PLFS/NSS distribution of workers by broad industry division (1977-78 to 2023-24)",
         "% of workers", [COMPARABILITY, NO_RULE,
               "Divisions follow NIC 2008 as the publisher groups them; earlier rounds were "
               "collected under earlier NIC vintages and the report presents them as one table."]),
        ("mospi.plfs_education",
         "PLFS/NSS literacy, educational-attainment distribution and employment rate by education level (2004-05 to 2023-24)",
         "%", [COMPARABILITY, NO_RULE,
               "Literacy and the attainment distribution stop at 2017-18: the 2023-24 report "
               "carries no household-and-population section, so there is no later observation "
               "of either in this source."]),
        ("mospi.plfs_social_groups",
         "PLFS/NSS labour-force participation, worker-population ratio and unemployment by "
         "social and religious group, with each group's share of the population "
         "(2004-05 to 2023-24)",
         "%", [COMPARABILITY, NO_RULE,
               "Two different quantities share this table and are never combined: a group's "
               "share of the population is a composition, while its participation, "
               "worker-population and unemployment rates are rates within that group. Neither "
               "is derived from, or weighted by, the other.",
               "Group labels are the publisher's own and both lists are closed. The 'all' row "
               "is MoSPI's own residual-inclusive aggregate — it includes groups the report "
               "does not name separately and cases where the group was not reported — so it is "
               "not the sum of the rows above it and is never re-derived as one.",
               "The group rates begin at 2017-18: participation by religious group is "
               "published for 2017-18, and the full set of rates for 2021-22, 2022-23 and "
               "2023-24. The population shares run back to 2004-05. No round carries both "
               "before 2014, so this series supports no before-and-after comparison."]),
        ("mospi.plfs_earnings",
         "PLFS average earnings of regular, casual and self-employed workers by quarter, sector and sex (2017-18 and 2023-24)",
         "₹", [NO_RULE,
               "Nominal rupees, not deflated. No price index is applied here, so the 2017-18 and "
               "2023-24 figures are not a real-terms comparison.",
               "PLFS rounds only; there is no NSS-EUS earnings counterpart in these reports, so "
               "this series has no pre-2014 observation."]),
    ]
    for series_id, name, unit, caveats in entries:
        catalog.register({**common, "series_id": series_id, "name": name,
                          "unit": unit, "caveats": caveats})
