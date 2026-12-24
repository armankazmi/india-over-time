"""Checks on the prepared data that the site displays."""
import json
import unittest
from datetime import date
from pathlib import Path

from pipeline.catalog import validate_entry

DATA = Path(__file__).resolve().parents[1] / "frontend" / "src" / "data"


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


if __name__ == "__main__":
    unittest.main()
