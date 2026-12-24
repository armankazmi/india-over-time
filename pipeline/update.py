"""Download new figures, rebuild the site data and report every change.

    python -m pipeline.update --due             # every overdue automatic release
    python -m pipeline.update mospi-cpi         # one release, by its id in schedule.toml
    python -m pipeline.update --report out.md   # also save the report

A release is put back as it was if it fails, loses figures or changes a finding.
"""
from __future__ import annotations

import argparse
import importlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import date
from pathlib import Path

import pandas as pd

from . import catalog, schedule
from .sources import MODULES

DATA = catalog.ROOT / "data"
SITE_DATA = catalog.ROOT / "frontend" / "src" / "data" / "dashboard.json"
# Number columns that say what a figure is about.
NUMBERED_LABELS = {
    "year", "month", "month_number", "fy", "end_year", "round_end_year", "round",
    "survey_round", "number", "lok_sabha", "installment",
}
PROVENANCE = {"source_ref", "source_url", "access_date", "snapshot_sha256"}

# The table and filter that show the newest month held for each monthly release.
NEWEST_MONTH = {
    "gst-monthly": ("gst_monthly", {}),
    "mospi-cpi": ("mospi_cpi_2024_current", {}),
    "mospi-iip": ("mospi_iip_2022_23_current", {"frequency": "monthly"}),
    "mospi-plfs-monthly": ("plfs_api_current", {"frequency": "monthly"}),
}
MONTHS = [
    "January", "February", "March", "April", "May", "June", "July",
    "August", "September", "October", "November", "December",
]


class Held(Exception):
    """The new figures need a person to look at them."""


def _label(value) -> str:
    if pd.isna(value):
        return ""
    return f"{value:g}" if isinstance(value, float) else str(value)


def _values(table: pd.DataFrame) -> dict[tuple, float]:
    """Return {(column, labels): value} for every figure in a table."""
    figures = [
        name for name in table.select_dtypes("number").columns if name not in NUMBERED_LABELS
    ]
    labels = [name for name in table.columns if name not in {*figures, *PROVENANCE}]
    result = {}
    seen = Counter()
    for row in table.to_dict("records"):
        key = tuple(_label(row[name]) for name in labels)
        seen[key] += 1
        if seen[key] > 1:
            key += (f"repeat {seen[key]}",)
        for figure in figures:
            if not pd.isna(row[figure]):
                result[(figure, key)] = float(row[figure])
    return result


def compare(old: pd.DataFrame, new: pd.DataFrame) -> dict[str, list]:
    before, after = _values(old), _values(new)
    return {
        "added": [(key, after[key]) for key in after.keys() - before.keys()],
        "removed": [(key, before[key]) for key in before.keys() - after.keys()],
        "revised": [
            (key, before[key], after[key])
            for key in before.keys() & after.keys() if before[key] != after[key]
        ],
    }


def _changes(old: Path, new: Path) -> dict[str, dict]:
    result = {}
    for path in sorted(new.glob("*.parquet")):
        if path.read_bytes() != (old / path.name).read_bytes():
            change = compare(pd.read_parquet(old / path.name), pd.read_parquet(path))
            if any(change.values()):
                result[path.stem] = change
    return result


def _conclusions(value, path: str) -> dict[str, str]:
    """Return every label and classification inside a comparison result."""
    if not isinstance(value, dict):
        return {}
    result = {}
    for name, item in value.items():
        if isinstance(item, str) and (name == "label" or name.endswith("classification")):
            result[f"{path} {name}"] = item
        result |= _conclusions(item, f"{path} {name}")
    return result


def _findings() -> dict[str, str]:
    result = {}
    for row in json.loads((DATA / "verdicts.json").read_text())["hypotheses"]:
        result[row["id"]] = f"{row['verdict']}, {row['confidence']}"
    comparison = json.loads((DATA / "two_decades.json").read_text())
    for row in comparison["metrics"] + comparison["families"]:
        result |= _conclusions(row, row["id"])
    return result


def _run(*command: str) -> None:
    subprocess.run([sys.executable, *command], cwd=catalog.ROOT, check=True,
                   stdout=subprocess.DEVNULL)


def _newest_month(name: str, filters: dict) -> str:
    table = pd.read_parquet(DATA / "tidy" / f"{name}.parquet")
    for column, value in filters.items():
        table = table[table[column].eq(value)]
    months = table.month.map(lambda month: MONTHS.index(month) + 1 if month in MONTHS else month)
    year, month = max(zip(table.year.astype(int), months.astype(int)))
    return f"{year}-{month:02d}"


def _set(release_id: str, field: str, value: str) -> None:
    """Change one field of a release and keep the rest of the file as it is."""
    text = schedule.SCHEDULE_PATH.read_text()
    pattern = rf'(id = "{re.escape(release_id)}"\n(?:(?!\[\[release\]\]).*\n)*?{field} = ).*'
    text, changed = re.subn(pattern, lambda match: match[1] + value, text)
    if changed != 1:
        raise ValueError(f"cannot update {field} in the schedule for {release_id}")
    schedule.SCHEDULE_PATH.write_text(text)


def _update_schedule(group: list[dict]) -> None:
    series = {item["series_id"]: item for item in catalog.load()["series"]}
    for release in group:
        if release["id"] in NEWEST_MONTH:
            _set(release["id"], "holds", f'"{_newest_month(*NEWEST_MONTH[release["id"]])}"')
        elif "next_release" in release:
            entry = series[release["series"][0]]
            try:
                published, prefix = date.fromisoformat(entry["last_updated"]), "Update of"
            except ValueError:
                published, prefix = date.fromisoformat(entry["access_date"]), "As served on"
            _set(release["id"], "holds", f'"{prefix} {published.day} {published:%B %Y}"')
            # The publisher announces the real date later, so expect it one period on.
            months = {"quarterly": 3, "yearly": 12}[release["frequency"]]
            following = pd.Timestamp(release["next_release"])
            while following.date() <= date.today():
                following += pd.DateOffset(months=months)
            _set(release["id"], "next_release", following.date().isoformat())
    _run("-m", "pipeline.schedule", "--write-docs")


def _group(releases: list[dict]) -> list[list[dict]]:
    """Put releases that share an adapter together, so that they are updated at once."""
    groups: list[list[dict]] = []
    for release in releases:
        shared = [
            group for group in groups
            if any(set(release["adapters"]) & set(other["adapters"]) for other in group)
        ]
        groups = [group for group in groups if group not in shared]
        groups.append([item for group in shared for item in group] + [release])
    return groups


def _update(group: list[dict]) -> None:
    adapters = {name for release in group for name in release["adapters"]}
    for name in sorted(adapters, key=MODULES.index):
        adapter = importlib.import_module(f"pipeline.sources.{name}")
        adapter.fetch()
        adapter.tidy()
        adapter.register()
    catalog.validate_all()
    _run("-m", "analysis")
    _run("frontend/scripts/export_data.py")


def update(group: list[dict], accept_findings: bool = False) -> dict:
    """Update releases that share an adapter. Put everything back if a person needs to look first."""
    saved_files = [SITE_DATA, schedule.SCHEDULE_PATH, schedule.DOCS_PATH]
    saved_files += [path for path in DATA.glob("*.json")]
    with tempfile.TemporaryDirectory() as folder:
        backup = Path(folder)
        shutil.copytree(DATA / "tidy", backup / "tidy")
        for path in saved_files:
            shutil.copy(path, backup / path.name)
        findings = _findings()
        try:
            _update(group)
            changes = _changes(backup / "tidy", DATA / "tidy")
            lost = {name: len(change["removed"]) for name, change in changes.items()
                    if change["removed"]}
            if lost:
                raise Held(f"Figures would be lost: {lost}", changes)
            after = _findings()
            findings_changed = [
                (key, value, after.get(key)) for key, value in findings.items()
                if after.get(key) != value
            ]
            if findings_changed and not accept_findings:
                raise Held("Findings would change:\n" + "".join(
                    f"\n- {key}: {old} → {new}" for key, old, new in findings_changed), changes)
            if changes:
                _update_schedule(group)
            return {"releases": group, "changes": changes, "held": None}
        except Exception as error:
            shutil.rmtree(DATA / "tidy")
            shutil.copytree(backup / "tidy", DATA / "tidy")
            for path in saved_files:
                shutil.copy(backup / path.name, path)
            changes = error.args[1] if isinstance(error, Held) else {}
            reason = error.args[0] if isinstance(error, Held) else f"{type(error).__name__}: {error}"
            return {"releases": group, "changes": changes, "held": reason}


def report(results: list[dict], limit: int = 40) -> str:
    lines = [f"# Data update, {date.today().isoformat()}"]
    for result in results:
        lines += ["", "## " + "; ".join(release["title"] for release in result["releases"]), ""]
        lines += [f"Source: {release['url']}" for release in result["releases"]] + [""]
        if result["held"]:
            lines += [f"**Not updated.** {result['held']}", ""]
        elif not result["changes"]:
            lines += ["No new figures.", ""]
        for name, change in result["changes"].items():
            lines.append(
                f"- `{name}`: {len(change['added'])} added, {len(change['revised'])} revised, "
                f"{len(change['removed'])} removed"
            )
        revised = [
            (name, *row) for name, change in result["changes"].items() for row in change["revised"]
        ]
        if revised:
            lines += ["", "| Table | Figure | Old | New |", "| --- | --- | --- | --- |"]
            for name, (figure, key), old, new in sorted(revised, key=str)[:limit]:
                label = ", ".join(part for part in key if part)
                lines.append(f"| `{name}` | {figure}: {label} | {old:g} | {new:g} |")
            if len(revised) > limit:
                lines.append(f"\nAnd {len(revised) - limit} more revised figures.")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Update series from their publishers.")
    parser.add_argument("releases", nargs="*", help="release ids from pipeline/schedule.toml")
    parser.add_argument("--due", action="store_true", help="update every overdue release")
    parser.add_argument("--accept-findings", action="store_true",
                        help="keep an update that changes a finding, after a person has agreed")
    parser.add_argument("--report", type=Path, help="save the report to this file")
    arguments = parser.parse_args()

    automatic = {
        release["id"]: release for release in schedule.load()
        if release["method"] == "automatic" and release["frequency"] != "ended"
    }
    wanted = list(arguments.releases)
    if arguments.due:
        wanted += [name for name, release in automatic.items()
                   if schedule.status(release, date.today()) == "overdue"]
    if unknown := set(wanted) - automatic.keys():
        parser.error(f"no automatic release called {', '.join(sorted(unknown))}")

    os.environ["PIPELINE_REFRESH"] = "1"
    results = []
    for group in _group(list(automatic.values())):
        names = [release["id"] for release in group]
        if set(names) & set(wanted):
            print(f"updating {', '.join(names)}", flush=True)
            results.append(update(group, arguments.accept_findings))
    text = report(results)
    print(text)
    if arguments.report:
        arguments.report.write_text(text)
    return 1 if any(result["held"] for result in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
