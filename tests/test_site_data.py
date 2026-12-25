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


class StatePageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "frontend" / "scripts"))
        import export_states
        cls.script = export_states
        cls.prepared = load("states.json")
        cls.measures = {measure["id"]: measure for measure in cls.prepared["measures"]}

    def test_the_page_matches_the_tables(self):
        self.assertEqual(self.script.build(), self.prepared)

    def test_each_question_is_complete(self):
        self.assertEqual(len(self.measures), len(self.prepared["measures"]))
        names = {state["id"] for state in self.prepared["states"]}
        self.assertEqual(len(names), 36)
        for measure in self.measures.values():
            with self.subTest(measure=measure["id"]):
                for field in ("question", "period", "gap", "source", "sourceUrl", "accessed"):
                    self.assertTrue(measure[field].strip(), f"{field} is empty")
                self.assertLessEqual(measure["states"].keys(), names)
                self.assertEqual(measure["india"] is None, measure["isTotal"])
                for state in measure["states"].values():
                    self.assertEqual(len(state["answer"]), 3)

    def test_missing_figures_are_left_out(self):
        self.assertNotIn("manipur", self.measures["electricity"]["states"])
        self.assertNotIn("goa", self.measures["life-expectancy"]["states"])

    def test_health_insurance_is_not_compared_between_states(self):
        self.assertFalse([id_ for id_ in self.measures if "insurance" in id_])

    def test_earlier_figures_need_the_same_boundary(self):
        self.assertNotIn("earlier", self.measures["electricity"]["states"]["jammu-and-kashmir"])
        self.assertNotIn("earlier", self.measures["under-five-deaths"]["states"]["andhra-pradesh"])
        self.assertIn("earlier", self.measures["under-five-deaths"]["states"]["kerala"])

    def test_three_year_averages_are_marked(self):
        deaths = self.measures["infant-deaths"]["states"]
        self.assertEqual({deaths[id_]["period"] for id_ in ("goa", "himachal-pradesh")}, {"2022-24"})
        self.assertNotIn("period", deaths["kerala"])
        self.assertNotIn("earlier", self.measures["under-five-deaths"]["states"]["himachal-pradesh"])

    def test_two_figures_for_one_state_are_refused(self):
        rows = self.script.pd.DataFrame({"state": ["Delhi", "NCT of Delhi"], "value": [1.0, 2.0]})
        with self.assertRaisesRegex(ValueError, "Two figures"):
            self.script.by_state(rows)

    def test_shares_close_to_none_or_all_are_worded_with_care(self):
        measure = next(row for row in self.script.MEASURES if row.id == "electricity")
        for value, words in ((99.7, "Almost all"), (100.0, "100 out of 100"), (0.3, "Fewer than 1 out of 100")):
            self.assertEqual(self.script.sentence(measure, value, "2025")[1], words)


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

    def test_quarters_of_the_financial_year_get_their_calendar_months(self):
        rows = [{"period": "2025-26:Q4", "rate": 8.6}, {"period": "2026-27:Q1", "rate": 7.8}]
        self.assertEqual(self.script.by_quarter(rows, "rate"), [
            (2026.0, "January to March 2026", 8.6), (2026.25, "April to June 2026", 7.8),
        ])

    def test_population_is_shown_in_crore(self):
        published = load("worldSeries.json")["metrics"]["SP.POP.TOTL"]["series"]["IND"][-1]
        shown = next(row for row in self.overview["measures"] if row["id"] == "population")["latest"]
        self.assertEqual((shown[0], shown[2]), (published[0], round(published[1] / 1e7, 6)))

    def test_changes_stay_within_one_run(self):
        yearly = [[2010, "2010", 9.0], [2014, "2014", 5.0], [2024, "2024", 6.26]]
        self.assertEqual(
            self.script.change(yearly, 1, False),
            {"amount": 1.3, "kind": "points", "since": "2014", "from": 5.0},
        )
        self.assertIsNone(self.script.change(yearly[-1:], 1, False))


class QuestionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "frontend" / "scripts"))
        import questions
        cls.script = questions

    def measure(self, id_, value, decimals=1, earlier=None, unit="% of people"):
        change = earlier and {"amount": round(value - earlier, 1), "since": "2014", "from": earlier}
        return {"id": id_, "latest": [2024, "2024", value], "decimals": decimals, "change": change, "unit": unit}

    def say(self, *args, **options):
        return "".join(self.script.answer(self.measure(*args, **options)))

    def test_every_measure_has_a_question(self):
        ids = {measure["id"] for measure in load("overview.json")["measures"]}
        self.assertEqual(set(self.script.QUESTIONS), ids)

    def test_a_rounded_share_says_about(self):
        self.assertTrue(self.say("clean-cooking", 81.0).startswith("81 out of 100"))
        self.assertTrue(self.say("clean-cooking", 81.4).startswith("About 81 out of 100"))

    def test_almost_all_is_not_written_as_all(self):
        self.assertIn("Almost everyone", self.say("electricity", 99.9))
        self.assertIn("100 out of 100", self.say("electricity", 100.0))
        self.assertIn("About 99 out of 100", self.say("electricity", 99.4))

    def test_a_fall_is_described_as_a_fall(self):
        self.assertIn("₹94.20", self.say("gdp-growth", -5.8, unit="%"))
        self.assertIn("2.0% less", self.say("farm-wages", 98.0, earlier=100.0, unit="index"))
        with self.assertRaises(ValueError):
            self.say("foreign-investment", -0.2, unit="% of GDP")

    def test_numbers_are_rounded_and_grouped_as_on_the_site(self):
        self.assertIn("3,633 kg", self.say("grain-harvest", 3632.5, decimals=0, unit="kg per hectare"))
        self.assertEqual(self.script.grouped(self.script.rounded(1234567.85, 1)), "12,34,567.9")
        self.assertEqual(self.script.grouped(self.script.rounded(87, 0)), "87")

    def test_pictures_compare_shares_with_the_whole_and_sizes_with_each_other(self):
        share = self.script.picture(self.measure("clean-cooking", 81.0, earlier=46.0))
        self.assertEqual(share, {"kind": "people", "filled": [0.46, 0.81]})
        size = self.script.picture(self.measure("upi", 200.0, earlier=100.0, unit="crore payments"))
        self.assertEqual(size, {"kind": "size", "filled": [0.5, 1.0]})
        self.assertIsNone(self.script.picture(self.measure("industrial-output", 13.2, earlier=-0.9, unit="%")))



class PageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "frontend" / "scripts"))
        import export_pages
        cls.script = export_pages
        cls.dashboard = load("dashboard.json")

    def test_the_pages_match_the_data_they_are_built_from(self):
        built = self.script.build()
        self.assertEqual(built["measures"], load("measurePages.json"))
        self.assertEqual(built["study"], load("study.json"))

    def test_growth_averages_agree_with_the_finding(self):
        finding = next(row for row in self.dashboard["verdicts"] if row["id"] == "E1")["statistics"]
        every_year, without_covid, _ = load("study.json")["economic-growth"]["ways"]
        self.assertEqual(every_year["before"], round(finding["pre2014_geomean_pct"], 1))
        self.assertEqual(every_year["after"], round(finding["post2014_geomean_incl_all_pct"], 1))
        self.assertEqual(without_covid["after"], round(finding["post2014_geomean_ex_covid_pct"], 1))

    def test_the_short_answer_on_growth_still_holds(self):
        every_year, *without_crises = load("study.json")["economic-growth"]["ways"]
        self.assertLessEqual(every_year["gap"], -0.5)
        for way in without_crises:
            self.assertLess(abs(way["gap"]), 0.5)

    def test_states_with_three_year_averages_are_left_out(self):
        states = [name for name, _ in load("measurePages.json")["infant-deaths"]["states"]["rows"]]
        self.assertIn("Kerala", states)
        self.assertNotIn("Himachal Pradesh", states)


if __name__ == "__main__":
    unittest.main()
