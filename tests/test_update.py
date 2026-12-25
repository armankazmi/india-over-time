import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

from pipeline import update


def table(*rows):
    return pd.DataFrame(rows, columns=["year", "month", "index", "access_date"])


class CompareTests(unittest.TestCase):
    def test_lists_added_revised_and_removed_figures(self):
        old = table((2026, "June", 1.0, "a"), (2026, "July", 2.0, "a"))
        new = table((2026, "July", 2.5, "b"), (2026, "August", 3.0, "b"))
        change = update.compare(old, new)
        self.assertEqual([value for _, value in change["added"]], [3.0])
        self.assertEqual([values[1:] for values in change["revised"]], [(2.0, 2.5)])
        self.assertEqual([value for _, value in change["removed"]], [1.0])

    def test_a_new_access_date_is_not_a_change(self):
        old, new = table((2026, "June", 1.0, "a")), table((2026, "June", 1.0, "b"))
        self.assertFalse(any(update.compare(old, new).values()))

    def test_periods_are_labels_even_when_they_are_numbers(self):
        old, new = table((2026, 5, 1.0, "a")), table((2026, 5, 1.0, "a"), (2026, 6, 2.0, "a"))
        change = update.compare(old, new)
        self.assertEqual((len(change["added"]), change["revised"]), (1, []))

    def test_a_figure_that_becomes_missing_is_removed(self):
        old, new = table((2026, "June", 1.0, "a")), table((2026, "June", None, "a"))
        self.assertEqual(len(update.compare(old, new)["removed"]), 1)


class GroupTests(unittest.TestCase):
    def test_releases_that_share_an_adapter_are_updated_together(self):
        releases = [
            {"id": "a", "adapters": ["one"]}, {"id": "b", "adapters": ["two"]},
            {"id": "c", "adapters": ["one", "two"]}, {"id": "d", "adapters": ["three"]},
        ]
        groups = [{item["id"] for item in group} for group in update._group(releases)]
        self.assertCountEqual(groups, [{"a", "b", "c"}, {"d"}])


class RestoreTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.data = Path(folder.name)
        (self.data / "tidy").mkdir()
        self.table = self.data / "tidy" / "prices.parquet"
        table((2026, "June", 1.0, "a"), (2026, "July", 2.0, "a")).to_parquet(self.table)
        self.verdicts = self.data / "verdicts.json"
        self.write_verdict("supported")
        self.write_comparison("Later period higher")
        (self.data / "world").mkdir()
        self.write_world(1.0)
        for name in ("site.json", "overview.json", "pages.json", "schedule.toml", "schedule.md"):
            (self.data / name).write_text("old")
        for target, name, path in (
            (update, "DATA", self.data),
            (update, "SITE_DATA", self.data / "site.json"),
            (update, "WORLD_DATA", self.data / "world"),
            (update, "OVERVIEW_DATA", self.data / "overview.json"),
            (update, "PAGE_DATA", [self.data / "pages.json"]),
            (update.schedule, "SCHEDULE_PATH", self.data / "schedule.toml"),
            (update.schedule, "DOCS_PATH", self.data / "schedule.md"),
        ):
            patch = mock.patch.object(target, name, path)
            patch.start()
            self.addCleanup(patch.stop)

    def write_world(self, value):
        (self.data / "world" / "POP.json").write_text(json.dumps(
            {"name": "Population", "series": {"IND": [[2025, value]]}}))

    def write_verdict(self, verdict):
        self.verdicts.write_text(json.dumps(
            {"hypotheses": [{"id": "E1", "verdict": verdict, "confidence": "high"}]}))

    def write_comparison(self, label):
        (self.data / "two_decades.json").write_text(json.dumps(
            {"metrics": [{"id": "growth", "later": {"label": label}}], "families": []}))

    def run_update(self, change):
        before = {path: path.read_bytes() for path in self.data.rglob("*") if path.is_file()}
        with (mock.patch.object(update, "_update", lambda group: change()),
              mock.patch.object(update, "_update_schedule")):
            result = update.update([])
        after = {path: path.read_bytes() for path in self.data.rglob("*") if path.is_file()}
        return result, before == after

    def test_new_figures_are_kept(self):
        def change():
            table((2026, "June", 1.0, "a"), (2026, "July", 2.5, "a")).to_parquet(self.table)
        result, unchanged = self.run_update(change)
        self.assertIsNone(result["held"])
        self.assertFalse(unchanged)

    def test_everything_is_put_back(self):
        def lose_a_figure():
            table((2026, "June", 1.0, "a")).to_parquet(self.table)

        def change_a_finding():
            (self.data / "site.json").write_text("new")
            self.write_verdict("not supported")

        def change_a_comparison():
            self.write_comparison("Broadly similar")

        def fail():
            self.table.unlink()
            self.write_world(2.0)
            raise ConnectionError("no answer")

        for change, reason in (
            (lose_a_figure, "Figures would be lost"), (change_a_finding, "Findings"),
            (change_a_comparison, "growth later label"), (fail, "no answer"),
        ):
            with self.subTest(change=change.__name__):
                result, unchanged = self.run_update(change)
                self.assertIn(reason, result["held"])
                self.assertTrue(unchanged)


if __name__ == "__main__":
    unittest.main()
