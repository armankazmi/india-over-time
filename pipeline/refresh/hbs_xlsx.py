"""Read the RBI Handbook workbooks and record what arrived."""
from __future__ import annotations

import hashlib
import json
import re
import warnings
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pandas as pd

from . import table_map

_FILENAME = re.compile(
    r"^(?P<family>HBS|RBIB|WSS) Table No\.?\s*"
    r"(?P<label>\d+[a-z]?(?:\(\w\))?)\s*_?\s*(?P<title>.+)$"
)
_FAMILIES = ("HBS", "RBIB", "WSS")


class DeliveryError(RuntimeError):
    """The delivery is not shaped the way the manifest contract requires."""


@dataclass(frozen=True)
class Entry:
    family: str          # HBS | RBIB | WSS
    label: str           # the number as printed in the filename, e.g. "52a", "18(b)"
    number: int          # its integer part, for comparison with the curated map
    title: str           # the printed title, verbatim from the filename
    path: Path
    sheets: tuple[str, ...]
    sha256: str

    @property
    def key(self) -> str:
        return f"{self.family} {self.label}"


@dataclass(frozen=True)
class Delivery:
    root: Path
    entries: tuple[Entry, ...]

    def family(self, family: str) -> tuple[Entry, ...]:
        return tuple(e for e in self.entries if e.family == family)

    def counts(self) -> dict[str, int]:
        return {f: len(self.family(f)) for f in _FAMILIES}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _sheets(path: Path) -> tuple[str, ...]:
    from openpyxl import load_workbook

    with warnings.catch_warnings():
        # These workbooks are generated without a default style; openpyxl warns once per
        # file and the warning says nothing about the data.
        warnings.simplefilter("ignore")
        book = load_workbook(path, read_only=True, data_only=True)
        try:
            return tuple(book.sheetnames)
        finally:
            book.close()


def index(root: Path) -> Delivery:
    """Every table in a delivery tree, keyed by what the publisher named it."""
    root = Path(root)
    if not root.is_dir():
        raise DeliveryError(f"no delivery at {root}")
    entries, unparsed = [], []
    for path in sorted(root.rglob("*.xlsx")):
        if path.name.startswith("~$"):
            continue
        match = _FILENAME.match(path.stem)
        if not match:
            unparsed.append(path.name)
            continue
        label = match["label"]
        entries.append(Entry(
            family=match["family"],
            label=label,
            number=int(re.match(r"\d+", label).group()),
            title=match["title"].strip(" _"),
            path=path,
            sheets=_sheets(path),
            sha256=_sha256(path),
        ))
    if unparsed:
        raise DeliveryError(
            f"{len(unparsed)} file(s) do not match the publisher's naming pattern: "
            f"{', '.join(sorted(unparsed)[:3])}")
    if not entries:
        raise DeliveryError(f"no tables found under {root}")
    return Delivery(root=root, entries=tuple(entries))


def manifest(delivery: Delivery, *, received: str | None = None) -> dict:
    """The committed record of a delivery. `data/raw/*` is gitignored, so the files
    themselves are never committed.
    """
    return {
        "source": "RBI statistical tables",
        "root": delivery.root.as_posix(),
        "received": received or date.today().isoformat(),
        "counts": delivery.counts(),
        "tables": [
            {
                "family": e.family,
                "number": e.label,
                "title": e.title,
                "file": e.path.relative_to(delivery.root).as_posix(),
                "sheets": list(e.sheets),
                "sha256": e.sha256,
            }
            for e in delivery.entries
        ],
    }


def write_manifest(delivery: Delivery, path: Path, *, received: str | None = None) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest(delivery, received=received), indent=2) + "\n")
    return path


@dataclass(frozen=True)
class ManifestDiff:
    added: tuple[str, ...] = ()
    removed: tuple[str, ...] = ()
    changed: tuple[str, ...] = ()

    @property
    def unchanged(self) -> bool:
        return not (self.added or self.removed or self.changed)


def compare_to_manifest(delivery: Delivery, path: Path | str) -> ManifestDiff:
    """What this delivery has that a committed manifest does not, and the reverse.
    This is how "an unchanged delivery is a no-op" is established.
    """
    record = json.loads(Path(path).read_text())
    before = {row["file"]: row["sha256"] for row in record["tables"]}
    after = {e.path.relative_to(delivery.root).as_posix(): e.sha256 for e in delivery.entries}
    return ManifestDiff(
        added=tuple(sorted(set(after) - set(before))),
        removed=tuple(sorted(set(before) - set(after))),
        changed=tuple(sorted(name for name in set(before) & set(after)
                             if before[name] != after[name])),
    )


def resolve(slug: str, delivery: Delivery) -> Entry:
    """The delivered table for a curated slug, or raise."""
    if slug not in table_map.TABLE_IDENTITY:
        raise table_map.TitleResolutionError(f"{slug!r} is not a curated table")
    identity = table_map.TABLE_IDENTITY[slug]
    wanted = table_map.normalise(identity.title)
    hits = [e for e in delivery.family("HBS") if table_map.normalise(e.title) == wanted]
    if not hits:
        raise table_map.TitleResolutionError(
            f"{slug!r}: {identity.title!r} is absent from this delivery")
    if len(hits) == 1:
        return hits[0]
    exact = [e for e in hits if e.number == identity.recorded]
    if len(exact) == 1:
        return exact[0]
    raise table_map.TitleResolutionError(
        f"{slug!r}: {identity.title!r} matches {len(hits)} delivered tables "
        f"({', '.join(sorted(e.key for e in hits))}) and the curated number "
        f"{identity.recorded} does not single one out")


def renumbering(delivery: Delivery) -> list[tuple[str, int, int]]:
    """(slug, recorded number, delivered number) wherever the two disagree."""
    drift = []
    for slug, identity in table_map.TABLE_IDENTITY.items():
        try:
            entry = resolve(slug, delivery)
        except table_map.TitleResolutionError:
            continue
        if entry.number != identity.recorded:
            drift.append((slug, identity.recorded, entry.number))
    return drift


def missing(delivery: Delivery) -> list[str]:
    """Curated slugs this delivery does not carry, in curated order."""
    absent = []
    for slug in table_map.TABLE_IDENTITY:
        try:
            resolve(slug, delivery)
        except table_map.TitleResolutionError:
            absent.append(slug)
    return absent


_FY = re.compile(r"^(19|20)\d{2}-\d{2,4}$")


def orientation(sheet_grid: pd.DataFrame) -> str:
    """`year_row`, `year_col`, or raise. Detected, then asserted - never assumed. The
    subscription export transposes the Handbook.
    """
    def clean(value) -> str:
        return re.sub(r"\s+", " ", str(value)).strip()

    down = sum(1 for value in sheet_grid.iloc[:, 1] if _FY.match(clean(value)))
    across = max((sum(1 for value in sheet_grid.iloc[i, 2:] if _FY.match(clean(value)))
                  for i in range(min(15, len(sheet_grid)))), default=0)
    if down >= 3 and down >= across:
        return "year_row"
    if across >= 3:
        return "year_col"
    raise DeliveryError(
        f"no year axis found: {down} year labels down column 1, {across} across a header row")


def grid(entry: Entry, sheet: str | int = 0) -> pd.DataFrame:
    """One sheet, in the convention the orientation parsers read."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return pd.read_excel(entry.path, sheet_name=sheet, header=None)
