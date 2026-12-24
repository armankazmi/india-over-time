"""Compare a new Handbook edition with the published tables. Writes nothing."""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pandas as pd

from ..sources import rbi_hbs
from . import hbs_xlsx, table_map


@dataclass
class TableParity:
    slug: str
    number: int
    published_cells: int = 0
    candidate_cells: int = 0
    identical: int = 0
    changed: list[tuple[str, int, float, float]] = field(default_factory=list)
    dropped_items: list[str] = field(default_factory=list)
    gained_items: list[str] = field(default_factory=list)
    periods_gained: list[int] = field(default_factory=list)
    error: str | None = None
    # Set only on the XLSX route, where one workbook may carry the same table under
    # several base years or format generations.
    sheet: str | None = None
    other_sheets: list[tuple[str, int, int]] = field(default_factory=list)
    # The second pass described in `fold`: same values, labels compared with case and
    # spacing folded.
    folded_identical: int = 0
    folded_changed: list[tuple[str, int, float, float]] = field(default_factory=list)
    folded_unmapped: list[str] = field(default_factory=list)
    fold_refused: str | None = None

    @property
    def overlap(self) -> int:
        return self.identical + len(self.changed)

    @property
    def rate(self) -> float:
        return self.identical / self.overlap if self.overlap else 0.0

    @property
    def folded_overlap(self) -> int:
        return self.folded_identical + len(self.folded_changed)

    @property
    def folded_rate(self) -> float:
        return self.folded_identical / self.folded_overlap if self.folded_overlap else 0.0


def fold(item: str) -> str:
    """An item label with case and spacing folded, and nothing else."""
    return " ".join(item.split()).casefold()


def parse(slug: str, grid: pd.DataFrame) -> pd.DataFrame:
    """Run the orientation parser registered for `slug` against a PDF grid."""
    number = next(n for n, (name, _kind) in rbi_hbs.TABLES.items() if name == slug)
    _name, kind = rbi_hbs.TABLES[number]
    if kind == "year_col":
        return rbi_hbs._parse_year_col(number, grid=grid)
    if kind == "year_col_item2":
        return rbi_hbs._parse_year_col(number, item_col=2, grid=grid)
    if kind == "year_row_cy":
        return rbi_hbs._parse_year_row(number, cy=True, grid=grid)
    if kind == "monthly_panels":
        return rbi_hbs._parse_cpi_monthly(number, grid=grid)
    return rbi_hbs._parse_year_row(number, grid=grid)


def parse_delivered(slug: str, grid: pd.DataFrame) -> pd.DataFrame:
    """Parse one delivered sheet, after asserting the orientation it is in."""
    number = next(n for n, (name, _kind) in rbi_hbs.TABLES.items() if name == slug)
    if rbi_hbs.TABLES[number][1] == "monthly_panels":
        # The delivered CPI-monthly sheet *is* year-row and would parse, but its
        # published vintage lives in rbi_hbs_monthly.parquet and is keyed on (panel,
        # month).
        raise NotImplementedError(f"{slug}: monthly-panel parity is not implemented")
    shape = hbs_xlsx.orientation(grid)
    if shape != "year_row":
        raise hbs_xlsx.DeliveryError(
            f"{slug}: delivered sheet is {shape}; the export has been year-row "
            "on every sheet checked, so this needs review before it is parsed")
    return rbi_hbs._parse_year_row(number, grid=grid)


def _decimals(value: float) -> int:
    text = repr(float(value))
    if "e" in text or "E" in text:
        return 0
    return len(text.split(".")[1].rstrip("0")) if "." in text else 0


def agrees(old_value: float, new_value: float) -> bool:
    """Does the candidate equal the published value to the published decimal?"""
    places = _decimals(old_value)
    quantum = Decimal(1).scaleb(-places)
    rounded = Decimal(repr(float(new_value))).quantize(quantum, rounding=ROUND_HALF_UP)
    return float(rounded) == float(old_value)


def published(slug: str) -> dict[tuple[str, int], float]:
    frame = pd.read_parquet(rbi_hbs.TIDY_FY)
    frame = frame[frame.table == slug]
    return {(row.item, int(row.fy)): float(row.value) for row in frame.itertuples()}


def compare(slug: str, number: int, candidate: pd.DataFrame) -> TableParity:
    result = TableParity(slug=slug, number=number)
    old = published(slug)
    if "item" not in candidate.columns:
        # The monthly-panel parser keys on (panel, month) rather than an item label, and
        # its published vintage lives in a different parquet.
        raise NotImplementedError(f"{slug}: monthly-panel parity is not implemented")
    new = {(row.item, int(row.fy)): float(row.value)
           for row in candidate.itertuples() if pd.notna(row.value)}
    result.published_cells, result.candidate_cells = len(old), len(new)

    for key in sorted(set(old) & set(new)):
        if agrees(old[key], new[key]):
            result.identical += 1
        else:
            result.changed.append((key[0], key[1], old[key], new[key]))
    old_items, new_items = {i for i, _ in old}, {i for i, _ in new}
    result.dropped_items = sorted(old_items - new_items)
    result.gained_items = sorted(new_items - old_items)
    result.periods_gained = sorted({fy for _, fy in new} - {fy for _, fy in old})
    _fold_pass(result, old, new)
    return result


def _fold_pass(result: TableParity,
               old: dict[tuple[str, int], float],
               new: dict[tuple[str, int], float]) -> None:
    """Second comparison with `fold` applied to the label. See `fold`."""
    folded_old, folded_new = {}, {}
    for source, target in ((old, folded_old), (new, folded_new)):
        for (item, fy), value in source.items():
            key = (fold(item), fy)
            if key in target and not agrees(target[key], value):
                # Two distinct labels folding onto one key with different values means
                # the fold is destroying a distinction this table relies on.
                result.fold_refused = f"label collision on {key[0]!r} at FY{fy}"
                return
            target[key] = value
    for key in sorted(set(folded_old) & set(folded_new)):
        if agrees(folded_old[key], folded_new[key]):
            result.folded_identical += 1
        else:
            result.folded_changed.append(
                (key[0], key[1], folded_old[key], folded_new[key]))
    result.folded_unmapped = sorted({i for i, _ in folded_old} - {i for i, _ in folded_new})


SUBSCRIPTION = Path("data/raw/rbi_subscription")


def run_xlsx(root: Path | str = SUBSCRIPTION,
             slugs: list[str] | None = None) -> list[TableParity]:
    """Parse and compare every curated table in a subscription delivery. Writes
    nothing.
    """
    delivery = hbs_xlsx.index(root)
    wanted = slugs or [s for s in table_map.TABLE_IDENTITY
                       if s in {name for name, _ in rbi_hbs.TABLES.values()}]
    results = []
    for slug in wanted:
        try:
            entry = hbs_xlsx.resolve(slug, delivery)
        except table_map.TitleResolutionError as exc:
            results.append(TableParity(slug=slug, number=-1, error=str(exc)))
            continue
        attempts: list[tuple[str, TableParity]] = []
        failures: list[str] = []
        for sheet in entry.sheets:
            try:
                candidate = parse_delivered(slug, hbs_xlsx.grid(entry, sheet))
                attempts.append((sheet, compare(slug, entry.number, candidate)))
            except Exception as exc:                               # noqa: BLE001
                failures.append(f"{sheet}: {type(exc).__name__}: {exc}")
        if not attempts:
            results.append(TableParity(slug=slug, number=entry.number,
                                       error="; ".join(failures)[:200]))
            continue
        attempts.sort(key=lambda pair: (pair[1].identical, pair[1].overlap), reverse=True)
        sheet, best = attempts[0]
        best.sheet = sheet
        best.other_sheets = [(name, r.identical, r.overlap) for name, r in attempts[1:]]
        results.append(best)
    return results


def report(results: list[TableParity]) -> str:
    lines = [f"{'table':<24} {'T#':>4} {'overlap':>8} {'identical':>10} {'rate':>7} "
             f"{'changed':>8} {'dropped':>8} {'gained':>7} {'folded':>16}  notes",
             "-" * 128]
    for r in sorted(results, key=lambda x: x.slug):
        if r.error:
            lines.append(f"{r.slug:<24} {r.number:>4} {'':>8} {'':>10} {'':>7} "
                         f"{'':>8} {'':>8} {'':>7} {'':>16}  ERROR {r.error[:44]}")
            continue
        note = []
        if r.periods_gained:
            note.append(f"+FY{','.join(str(p) for p in r.periods_gained)}")
        if r.gained_items:
            note.append(f"+{len(r.gained_items)} item(s)")
        if r.sheet:
            note.append(f"[{r.sheet}]")
        if r.other_sheets:
            note.append("also " + ", ".join(f"{n} {i}/{o}" for n, i, o in r.other_sheets))
        if r.fold_refused:
            folded = "refused"
        elif r.folded_overlap == r.overlap and r.folded_identical == r.identical:
            folded = "—"
        else:
            folded = f"{r.folded_identical}/{r.folded_overlap} {r.folded_rate:.1%}"
        lines.append(f"{r.slug:<24} {r.number:>4} {r.overlap:>8} {r.identical:>10} "
                     f"{r.rate:>6.1%} {len(r.changed):>8} {len(r.dropped_items):>8} "
                     f"{len(r.gained_items):>7} {folded:>16}  {' '.join(note)}")
    return "\n".join(lines)


if __name__ == "__main__":
    outcome = run_xlsx()
    print(report(outcome))
