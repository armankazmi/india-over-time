"""Checks on the update schedule in pipeline/schedule.toml."""
import json
import unittest
from datetime import date
from pathlib import Path

from pipeline import schedule

DASHBOARD = Path(__file__).resolve().parents[1] / "frontend" / "src" / "data" / "dashboard.json"

# The site's tables that show how far each dated release has been loaded.
TABLES = {
    "rbi-reserves": ("rbi_forex_weekly",),
    "rbi-policy-rate": ("rbi_policy",),
    "gst-monthly": ("gst", "gst_state"),
    "mospi-cpi": ("cpi_2024_national", "cpi_2024_states"),
    "rbi-core-cpi": ("rbi_core_cpi",),
    "rbi-trade-payments": ("rbi_upi",),
    "mospi-cpi-2012": ("cpi",),
    "mospi-iip": ("iip_current",),
    "mospi-plfs-monthly": ("plfs_current", "plfs_youth"),
}
MONTHS = [
    "January", "February", "March", "April", "May", "June", "July",
    "August", "September", "October", "November", "December",
]


def month(row):
    if "date" in row:
        return row["date"]
    if row.get("frequency", "monthly") != "monthly":
        return ""
    return f"{row['year']:.0f}-{MONTHS.index(row['month']) + 1:02d}"


def release(**changes):
    fields = {
        "id": "example", "title": "Example", "frequency": "monthly", "method": "manual",
        "holds": "2026-11", "lag_days": 12, "grace_days": 3, "timing": "12th of the next month",
        "url": "https://example.org/", "series": ["example.series"],
    }
    fields.update(changes)
    return {name: value for name, value in fields.items() if value is not None}


class ScheduleFileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.releases = schedule.load()
        cls.dashboard = json.loads(DASHBOARD.read_text(encoding="utf-8"))

    def test_every_published_series_is_scheduled_once(self):
        scheduled = [series for item in self.releases for series in item["series"]]
        published = [entry["series_id"] for entry in self.dashboard["catalog"]]
        self.assertCountEqual(scheduled, published)

    def test_held_periods_match_the_site_data(self):
        holds = {item["id"]: item["holds"] for item in self.releases}
        for name, tables in TABLES.items():
            for table in tables:
                with self.subTest(release=name, table=table):
                    latest = max(month(row) for row in self.dashboard["series"][table])
                    self.assertEqual(holds[name], latest)

    def test_held_quarters_match_the_site_data(self):
        holds = {item["id"]: item["holds"] for item in self.releases}
        for name, table in (("rbi-balance-of-payments", "rbi_bop"), ("mospi-gdp", "gdp_quarterly_growth")):
            with self.subTest(release=name):
                latest = max(row["period"] for row in self.dashboard["series"][table])
                year, quarter = int(latest[:4]), int(latest[-1])  # 2025-26:Q4 is January to March 2026
                expected = f"{year + 1}-Q1" if quarter == 4 else f"{year}-Q{quarter + 1}"
                self.assertEqual(holds[name], expected)

    def test_docs_page_is_up_to_date(self):
        self.assertEqual(
            schedule.DOCS_PATH.read_text(encoding="utf-8"), schedule.docs(self.releases),
            "run python3 -m pipeline.schedule --write-docs",
        )


class DueDateTests(unittest.TestCase):
    def test_due_date_follows_the_period_after_the_one_held(self):
        cases = (
            ("daily", "2026-12-31", 1, date(2027, 1, 2)),
            ("weekly", "2026-12-25", 7, date(2027, 1, 8)),
            ("monthly", "2026-11", 12, date(2027, 1, 12)),
            ("monthly", "2026-12", 12, date(2027, 2, 12)),
            ("quarterly", "2026-Q3", 90, date(2027, 3, 31)),
            ("quarterly", "2026-Q4", 90, date(2027, 6, 29)),
        )
        for frequency, holds, lag, expected in cases:
            with self.subTest(frequency=frequency, holds=holds):
                item = release(frequency=frequency, holds=holds, lag_days=lag)
                self.assertEqual(schedule.due_date(item), expected)

    def test_status_changes_only_after_the_grace_period(self):
        item = release()  # December 2026, due 12 January 2027 with 3 days of grace
        self.assertEqual(schedule.status(item, date(2027, 1, 15)), "current")
        self.assertEqual(schedule.status(item, date(2027, 1, 16)), "overdue")

    def test_unscheduled_releases_need_a_check_and_ended_ones_need_nothing(self):
        unscheduled = release(frequency="irregular", lag_days=None, check_by=date(2027, 1, 1))
        ended = release(frequency="ended", lag_days=None)
        self.assertEqual(schedule.status(unscheduled, date(2027, 2, 1)), "check")
        self.assertEqual(schedule.status(ended, date(2030, 1, 1)), "ended")


class ValidationTests(unittest.TestCase):
    def test_a_complete_release_is_accepted(self):
        schedule.validate(release())

    def test_mistakes_are_rejected(self):
        mistakes = {
            "unknown frequency": {"frequency": "fortnightly"},
            "unknown method": {"method": "guess"},
            "misspelled field": {"grace_dayz": 3},
            "automatic without an adapter": {"method": "automatic"},
            "missing timing": {"timing": None},
            "no series": {"series": []},
            "no due date": {"lag_days": None},
            "two due dates": {"check_by": date(2027, 1, 1)},
            "due date after the end": {"frequency": "ended"},
            "unreadable period": {"holds": "November 2026"},
            "date written as text": {"lag_days": None, "next_release": "2027-01-01"},
            "negative grace": {"grace_days": -1},
        }
        for name, changes in mistakes.items():
            with self.subTest(name), self.assertRaises(schedule.ScheduleError):
                schedule.validate(release(**changes))


if __name__ == "__main__":
    unittest.main()
