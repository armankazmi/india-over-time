"""Read and write the figures for other countries, one file for each measure."""
from __future__ import annotations

import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "src" / "data"
COUNTRIES = DATA / "worldCountries.json"
SERIES = DATA / "world"


def load() -> dict:
    return {
        "countries": json.loads(COUNTRIES.read_text()),
        "metrics": {path.stem: json.loads(path.read_text()) for path in sorted(SERIES.glob("*.json"))},
    }


def save(countries: list[dict], metrics: dict[str, dict]) -> None:
    SERIES.mkdir(parents=True, exist_ok=True)
    write(COUNTRIES, countries)
    for code, metric in metrics.items():
        write(SERIES / f"{code}.json", metric)


def write(path: Path, content) -> None:
    path.write_text(json.dumps(content, ensure_ascii=False, separators=(",", ":")) + "\n")
