"""Recalculate the findings, peer benchmarks and data gaps.

    python -m analysis
    python -m analysis --write-docs   # rebuild docs/FINDINGS.md
"""
from __future__ import annotations

import json
import sys
from datetime import date

from pipeline import catalog

from . import benchmarks, hypotheses, rules, two_decades

VERDICTS = catalog.ROOT / "data" / "verdicts.json"
GAPS = catalog.ROOT / "data" / "gaps.json"


def build_gaps() -> dict:
    cat = json.loads((catalog.ROOT / "data" / "catalog.json").read_text())["series"]
    entries = []
    for s in sorted(cat, key=lambda s: s["series_id"]):
        if s.get("caveats") or s.get("reconstructed"):
            entries.append({
                "series_id": s["series_id"], "name": s["name"],
                "reconstructed": bool(s.get("reconstructed")),
                "caveats": s.get("caveats", []),
            })
    source_gap_path = catalog.ROOT / "data" / "source_gaps.json"
    acquisition_gaps = (json.loads(source_gap_path.read_text()).get("gaps", [])
                        if source_gap_path.exists() else [])
    return {"generated_from": "data/catalog.json caveats + data/source_gaps.json",
            "structural_gaps": [
                "Census 2021 not conducted; post-2021 population denominators are projections.",
                "No comparable consumption-poverty series (HCES 2022-23 methodology break).",
                "PLFS starts 2017-18 and breaks again at Jan 2025. Earlier NSS "
                "Employment-Unemployment rounds are published beside it by MoSPI and are held "
                "as evidence, but the join is a change of survey instrument, not a continuous "
                "series: rural male unemployment reads 1.7% in 2011-12 and 5.8% in 2017-18.",
                "Admin-vs-survey divergences (ODF vs NFHS sanitation, JJM vs NFHS tap water, "
                "HMIS vs NFHS immunization) are reported as findings.",
                "Doing Business discontinued 2021 (data-integrity issue) - historical only.",
            ],
            "series_caveats": entries,
            "acquisition_gaps": acquisition_gaps}


def main() -> None:
    results = [fn() for fn in hypotheses.ALL]
    computed = [r["id"] for r in results if r["computed"]]
    pending = [r["id"] for r in results if not r["computed"]]
    doc = {
        "generated": date.today().isoformat(),
        "rubrics": "docs/FINDINGS.md",
        "computed": computed,
        "pending": pending,
        "hypotheses": results,
    }
    VERDICTS.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
    (catalog.ROOT / "data" / "benchmarks.json").write_text(
        json.dumps(benchmarks.build(), indent=None, separators=(",", ":"),
                   ensure_ascii=False) + "\n")
    GAPS.write_text(json.dumps(build_gaps(), indent=1, ensure_ascii=False) + "\n")
    for r in results:
        tag = f"{r['verdict']}" + (f" ({r['confidence']})" if r["confidence"] else "")
        print(f"  {r['id']:3} {tag}")
    print(f"verdicts: {len(computed)} computed, {len(pending)} pending inputs")


if __name__ == "__main__":
    if sys.argv[1:] == ["--write-docs"]:
        rules.main()
    else:
        main()
        two_decades.main()
