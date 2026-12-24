"""Checks on the prepared data that the site displays."""
import json
import sys
import unittest
from datetime import date
from pathlib import Path

from pipeline.catalog import validate_entry

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "frontend" / "src" / "data"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


class DashboardDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dashboard = load("dashboard.json")

    def test_every_catalogued_series_is_fully_described(self):
        for entry in self.dashboard["catalog"]:
            with self.subTest(series=entry.get("series_id")):
                validate_entry(entry)
                for field in ("name", "source", "source_url", "unit", "last_updated"):
                    self.assertTrue(entry[field].strip(), f"{field} is empty")

    def test_series_ids_are_unique_and_counted(self):
        ids = [entry["series_id"] for entry in self.dashboard["catalog"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(ids), self.dashboard["meta"]["series_count"])

    def test_no_series_is_empty(self):
        empty = [name for name, rows in self.dashboard["series"].items() if not rows]
        self.assertEqual(empty, [])

    def test_sources_were_read_before_the_data_was_generated(self):
        generated = date.fromisoformat(self.dashboard["meta"]["generated"])
        for entry in self.dashboard["catalog"]:
            with self.subTest(series=entry["series_id"]):
                self.assertLessEqual(date.fromisoformat(entry["access_date"]), generated)


class WorldDataTests(unittest.TestCase):
    def test_each_measure_has_a_source_unit_and_indian_values(self):
        for code, metric in load("worldSeries.json")["metrics"].items():
            with self.subTest(metric=code):
                for field in ("name", "unit", "source"):
                    self.assertTrue(metric[field].strip(), f"{field} is empty")
                self.assertTrue(metric["series"].get("IND"), "no values for India")


class OverviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "frontend" / "scripts"))
        import export_overview
        cls.script = export_overview
        cls.overview = load("overview.json")

    def test_the_page_matches_the_data_it_is_built_from(self):
        self.assertEqual(self.script.build(), self.overview)

    def test_each_measure_is_complete(self):
        ids = [measure["id"] for measure in self.overview["measures"]]
        self.assertEqual(len(ids), len(set(ids)))
        for measure in self.overview["measures"]:
            with self.subTest(measure=measure["id"]):
                for field in ("title", "what", "unit", "source", "sourceUrl", "accessed"):
                    self.assertTrue(measure[field].strip(), f"{field} is empty")
                self.assertIsNotNone(measure["latest"][2])
                self.assertEqual("breakNote" in measure, len(measure["runs"]) > 1)
                times = [point[0] for run in measure["runs"] for point in run]
                self.assertEqual(times, sorted(set(times)))

    def test_changes_stay_within_one_run(self):
        yearly = [[2010, "2010", 9.0], [2014, "2014", 5.0], [2024, "2024", 6.26]]
        self.assertEqual(
            self.script.change(yearly, 1, False),
            {"amount": 1.3, "kind": "points", "since": "2014", "from": 5.0},
        )
        self.assertIsNone(self.script.change(yearly[-1:], 1, False))


if __name__ == "__main__":
    unittest.main()
