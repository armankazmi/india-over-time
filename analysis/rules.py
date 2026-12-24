"""Write docs/FINDINGS.md from the rules in data/question_registry.json."""
from __future__ import annotations

import json

from pipeline import catalog

REGISTRY = catalog.ROOT / "data" / "question_registry.json"
VERDICTS = catalog.ROOT / "data" / "verdicts.json"
PAGE = catalog.ROOT / "docs" / "FINDINGS.md"

INTRO = """# How findings are decided

Each finding compares official figures with a rule that was fixed in advance. This page
is generated from `data/question_registry.json`. After changing a rule, run
`python -m analysis --write-docs`.

A rule change is a decision for the maintainer. New data can change a finding, but the rule
must not be adjusted to keep or avoid one. A finding says what the figures show, not who
caused it.
"""


def render() -> str:
    questions = {
        row["id"]: row["question"] for row in json.loads(VERDICTS.read_text())["hypotheses"]
    }
    parts = [INTRO]
    for item in json.loads(REGISTRY.read_text())["questions"]:
        rule = item["rubric"]
        parts.append(f"## {item['id']}\n\n{questions[item['id']]}\n\n{rule['summary']}\n")
        parts.append(f"- Baseline: {item['baseline']}")
        if rule.get("confidence_cap"):
            parts.append(f"- Highest confidence allowed: {rule['confidence_cap']}")
        parts.extend(f"- Limit: {text}" for text in item["limitations"])
        parts.append("")
    return "\n".join(parts)


def main() -> None:
    PAGE.write_text(render())
