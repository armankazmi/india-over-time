"""Check a new Handbook edition, and add it only if nothing needs review.

    python -m pipeline.refresh.rbi_hbs            # report only
    python -m pipeline.refresh.rbi_hbs --write    # add new periods if the check passes
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import pandas as pd

from ..sources import rbi_hbs as source
from . import hbs_xlsx, parity, policy, table_map

REPORTS = Path("data/manifests/rbi_subscription")


@dataclass
class RunReport:
    delivery: Path
    decisions: dict[str, policy.Decision] = field(default_factory=dict)
    written: bool = False
    write_error: str | None = None
    unchanged_since: str | None = None

    @property
    def findings(self) -> list[policy.Finding]:
        return [f for d in self.decisions.values() for f in d.findings]

    @property
    def blocking(self) -> list[policy.Finding]:
        return [f for f in self.findings if f.blocking]

    @property
    def clean(self) -> bool:
        return not self.blocking

    def text(self) -> str:
        lines = [f"RBI refresh gate — delivery {self.delivery}",
                 f"run {date.today().isoformat()}",
                 ""]
        if self.unchanged_since:
            lines.append(f"NO-OP — every file matches the manifest at {self.unchanged_since}; "
                         "nothing was parsed and nothing was written")
            return "\n".join(lines)
        for slug in sorted(self.decisions):
            decision = self.decisions[slug]
            state = "clean" if decision.clean else f"{len(decision.blocking)} blocking"
            lines.append(f"{slug} ({state})")
            for finding in decision.findings:
                lines.append(f"    {finding}")
            lines.append("")
        verdict = "CLEAN — a write is permitted" if self.clean else (
            f"STOPPED — {len(self.blocking)} blocking finding(s); nothing is written")
        lines.append(verdict)
        if self.written:
            lines.append(f"written: {source.TIDY_FY}")
        elif self.write_error:
            lines.append(f"write refused: {self.write_error}")
        return "\n".join(lines)


def _held_estimate_status(slug: str) -> dict[int, str]:
    """The estimate note of the edition the published vintage was read from."""
    number = next((n for n, (name, _k) in source.TABLES.items() if name == slug), None)
    if number is None:
        return {}
    try:
        return policy.estimate_status(source._grid(number))
    except (FileNotFoundError, OSError):
        return {}


def gate(delivery_root: Path | str = parity.SUBSCRIPTION,
         since: Path | str | None = None) -> RunReport:
    """Compare, classify and report. Writes nothing, ever. `since` is a committed
    manifest from an earlier delivery.
    """
    delivery_root = Path(delivery_root)
    report = RunReport(delivery=delivery_root)
    delivery = hbs_xlsx.index(delivery_root)

    if since is not None:
        difference = hbs_xlsx.compare_to_manifest(delivery, since)
        if difference.unchanged:
            report.unchanged_since = str(since)
            return report

    drift = hbs_xlsx.renumbering(delivery)
    results = parity.run_xlsx(delivery_root)
    for result in results:
        try:
            entry = hbs_xlsx.resolve(result.slug, delivery)
            delivered = policy.estimate_status(hbs_xlsx.grid(entry, result.sheet or 0))
        except table_map.TitleResolutionError:
            delivered = {}
        report.decisions[result.slug] = policy.classify(
            result, delivered, _held_estimate_status(result.slug))

    for slug, recorded, delivered_number in drift:
        # Reported, never silently accepted: a renumbered table resolves on its title,
        # and the number moving is a fact the human needs to see.
        report.decisions.setdefault(slug, policy.Decision()).add(policy.Finding(
            slug, "table renumbered", f"{recorded} -> {delivered_number}", blocking=False))
    return report


def _rebuild(delivery_root: Path) -> pd.DataFrame:
    """The tidy frame as this delivery would produce it, using the source parsers."""
    delivery = hbs_xlsx.index(delivery_root)
    frames = []
    for number, (slug, kind) in source.TABLES.items():
        if kind == "monthly_panels":
            continue
        try:
            entry = hbs_xlsx.resolve(slug, delivery)
        except table_map.TitleResolutionError:
            continue        # absent from the delivery; the gate has already said so
        frame = parity.parse_delivered(slug, hbs_xlsx.grid(entry, entry.sheets[0]))
        frame["table"] = slug
        frames.append(frame)
    return pd.concat(frames, ignore_index=True)[["table", "item", "fy", "value"]]


def write(delivery_root: Path | str = parity.SUBSCRIPTION,
          since: Path | str | None = None) -> RunReport:
    """Run the gate and, only if it is clean, write the refreshed tidy table."""
    delivery_root = Path(delivery_root)
    report = gate(delivery_root, since=since)
    if report.unchanged_since:
        # An unchanged delivery is a no-op in both directions: it neither writes nor
        # reports a gate result it did not compute.
        return report
    if not report.clean:
        report.write_error = f"{len(report.blocking)} blocking finding(s)"
        return report

    published = pd.read_parquet(source.TIDY_FY)
    candidate = _rebuild(delivery_root)
    source._check_no_colliding_keys(candidate)

    # Additive by construction, asserted rather than trusted.
    covered = set(candidate.table.unique())
    merged = pd.concat([published[~published.table.isin(covered)], candidate],
                       ignore_index=True)
    old = {(r.table, r.item, int(r.fy)): float(r.value) for r in published.itertuples()}
    new = {(r.table, r.item, int(r.fy)): float(r.value) for r in merged.itertuples()}
    missing = sorted(set(old) - set(new))
    if missing:
        report.write_error = f"write would drop {len(missing)} published cell(s), e.g. {missing[:3]}"
        return report
    # Only keys present in both: the two checks answer different questions and a missing
    # key must fail as "dropped", not as a KeyError raised while asking a question about
    # a value that is not there.
    moved = [key for key in set(old) & set(new) if not parity.agrees(old[key], new[key])]
    if moved:
        report.write_error = f"write would move {len(moved)} published cell(s), e.g. {moved[:3]}"
        return report

    merged.to_parquet(source.TIDY_FY, index=False)
    report.written = True
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--delivery", default=str(parity.SUBSCRIPTION))
    parser.add_argument("--write", action="store_true",
                        help="write the refreshed tidy table if, and only if, the gate is clean")
    parser.add_argument("--report", default=None,
                        help="also write the report to this path")
    parser.add_argument("--since", default=None,
                        help="a committed manifest; an identical delivery is a no-op")
    args = parser.parse_args(argv)

    report = (write(args.delivery, since=args.since) if args.write
              else gate(args.delivery, since=args.since))
    text = report.text()
    print(text)
    if args.report:
        Path(args.report).parent.mkdir(parents=True, exist_ok=True)
        Path(args.report).write_text(text + "\n")
    return 0 if report.clean else 1


if __name__ == "__main__":
    raise SystemExit(main())
