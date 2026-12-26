"""List when each published series is due for an update.

    python -m pipeline.schedule

The schedule is in schedule.toml.
"""
from __future__ import annotations

import re
import tomllib
from calendar import monthrange
from datetime import date, timedelta
from pathlib import Path

SCHEDULE_PATH = Path(__file__).with_name("schedule.toml")

FREQUENCIES = ("daily", "weekly", "monthly", "quarterly", "yearly", "irregular", "ended")
METHODS = ("automatic", "supplied", "manual")
TEXT_FIELDS = ("id", "title", "frequency", "method", "holds", "timing", "url")
DUE_FIELDS = {"lag_days": int, "next_release": date, "check_by": date}
KNOWN_FIELDS = {*TEXT_FIELDS, *DUE_FIELDS, "adapters", "grace_days", "series"}


class ScheduleError(ValueError):
    pass


def _month_end(year: int, month: int) -> date:
    return date(year, month, monthrange(year, month)[1])


def next_period_end(frequency: str, holds: str) -> date:
    """Return the last day of the period that follows the one held."""
    if frequency == "daily":
        return date.fromisoformat(holds) + timedelta(days=1)
    if frequency == "weekly":
        return date.fromisoformat(holds) + timedelta(days=7)
    if frequency == "monthly" and (match := re.fullmatch(r"(\d{4})-(\d{2})", holds)):
        year, month = map(int, match.groups())
        return _month_end(year + month // 12, month % 12 + 1)
    if frequency == "quarterly" and (match := re.fullmatch(r"(\d{4})-Q([1-4])", holds)):
        year, quarter = map(int, match.groups())
        return _month_end(year + quarter // 4, quarter % 4 * 3 + 3)
    raise ScheduleError(f"cannot read the {frequency} period {holds!r}")


def due_date(release: dict) -> date | None:
    """Return the day the next update is expected, or None if there is none."""
    if release["frequency"] == "ended":
        return None
    if "lag_days" in release:
        end = next_period_end(release["frequency"], release["holds"])
        return end + timedelta(days=release["lag_days"])
    return release.get("next_release") or release["check_by"]


def status(release: dict, today: date) -> str:
    due = due_date(release)
    if due is None:
        return "ended"
    if today <= due + timedelta(days=release.get("grace_days", 0)):
        return "current"
    return "check" if "check_by" in release else "overdue"


def validate(release: dict) -> None:
    name = release.get("id", "<no id>")
    for field in TEXT_FIELDS:
        if not isinstance(release.get(field), str) or not release[field].strip():
            raise ScheduleError(f"{name}: {field} must be text")
    if unknown := set(release) - KNOWN_FIELDS:
        raise ScheduleError(f"{name}: unknown fields {sorted(unknown)}")
    if release["frequency"] not in FREQUENCIES:
        raise ScheduleError(f"{name}: frequency must be one of {FREQUENCIES}")
    if release["method"] not in METHODS:
        raise ScheduleError(f"{name}: method must be one of {METHODS}")
    if release["method"] == "automatic" and "adapters" not in release:
        raise ScheduleError(f"{name}: automatic releases need adapters")
    if release["method"] == "manual" and "adapters" in release:
        raise ScheduleError(f"{name}: manual releases cannot have adapters")
    if not release.get("series"):
        raise ScheduleError(f"{name}: series is empty")
    due_fields = [field for field in DUE_FIELDS if field in release]
    if len(due_fields) != (0 if release["frequency"] == "ended" else 1):
        raise ScheduleError(f"{name}: needs one of {tuple(DUE_FIELDS)}, or none if ended")
    for field in due_fields:
        if type(release[field]) is not DUE_FIELDS[field]:
            raise ScheduleError(f"{name}: {field} must be a {DUE_FIELDS[field].__name__}")
    grace = release.get("grace_days", 0)
    if type(grace) is not int or grace < 0:
        raise ScheduleError(f"{name}: grace_days must be zero or more")
    due_date(release)  # raises if the period cannot be read


def load(path: Path = SCHEDULE_PATH) -> list[dict]:
    releases = tomllib.loads(path.read_text(encoding="utf-8"))["release"]
    for release in releases:
        validate(release)
    for label, values in (
        ("release id", [release["id"] for release in releases]),
        ("series", [series for release in releases for series in release["series"]]),
    ):
        if repeated := sorted({value for value in values if values.count(value) > 1}):
            raise ScheduleError(f"repeated {label}: {repeated}")
    return releases


def report(releases: list[dict], today: date) -> str:
    order = {"overdue": 0, "check": 1, "current": 2, "ended": 3}
    rows = sorted(
        ((status(release, today), due_date(release), release) for release in releases),
        key=lambda row: (order[row[0]], row[1] or date.max),
    )
    lines = [f"{'Status':8} {'Due':10} {'Frequency':10} {'Series':>6}  Release (on the site)"]
    for state, due, release in rows:
        lines.append(
            f"{state:8} {str(due or '-'):10} {release['frequency']:10} {len(release['series']):6}  "
            f"{release['title']} ({release['holds']})"
        )
    return "\n".join(lines)


def main() -> None:
    print(report(load(), date.today()))


if __name__ == "__main__":
    main()
