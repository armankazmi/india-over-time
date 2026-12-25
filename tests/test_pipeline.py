import importlib.util
import json
import unittest

import pandas as pd

from analysis import hypotheses, rules, two_decades
from pipeline import catalog
from pipeline.sources import MODULES, mospi_gdp


def read(name):
    return json.loads((catalog.ROOT / name).read_text())


def as_json(value):
    return json.loads(json.dumps(value, ensure_ascii=False))


class PipelineTests(unittest.TestCase):
    maxDiff = 2000

    def test_findings_follow_from_the_tables(self):
        published = {row["id"]: row for row in read("data/verdicts.json")["hypotheses"]}
        for calculate in hypotheses.ALL:
            result = as_json(calculate())
            with self.subTest(finding=result["id"]):
                self.assertEqual(result, published[result["id"]])

    def test_fixed_period_comparison_follows_from_the_tables(self):
        expected = read("data/two_decades.json")
        result = as_json(two_decades.compute())
        self.assertEqual(result["metrics"], expected["metrics"])

    def test_the_2014_to_2024_governance_change_stops_at_2024(self):
        findings = {row["id"]: row for row in read("data/verdicts.json")["hypotheses"]}
        compared = {row["id"]: row for row in read("data/two_decades.json")["metrics"]}
        for code, scores in findings["G3"]["statistics"]["indicators"].items():
            years = compared[f"wgi_{code.removeprefix('GOV_WGI_')}"]["anchor_uncertainty"]
            self.assertEqual(years["later"]["year"], 2024)
            self.assertAlmostEqual(
                scores["anchor_2014_2024"]["india_change"],
                years["later"]["score"] - years["earlier"]["score"], delta=0.011)

    def test_site_data_is_built_from_the_tables(self):
        path = catalog.ROOT / "frontend/scripts/export_data.py"
        spec = importlib.util.spec_from_file_location("export_data", path)
        export = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(export)
        built, published = as_json(export.build()), read("frontend/src/data/dashboard.json")
        self.assertEqual(built.keys(), published.keys())
        for section in built:
            with self.subTest(section=section):
                self.assertTrue(built[section] == published[section], f"{section} is out of date")

    def test_rules_page_matches_the_registry(self):
        self.assertEqual(rules.PAGE.read_text(), rules.render())

    def test_the_newest_gdp_estimate_is_used_and_forecasts_are_not(self):
        def row(year, revision, value):
            return {"base_year": "2022-23", "year": year, "revision": revision, "constant_price": value}
        table = mospi_gdp.newest_estimates(pd.DataFrame([
            row("2024-25", "First Revised Estimates", "7.2"),
            row("2024-25", "Provisional Estimates", "7.0"),
            row("2025-26", "Second Advance Estimates", "7.6"),
        ]))
        self.assertEqual(table.constant_price.tolist(), ["7.2"])
        with self.assertRaisesRegex(ValueError, "unknown GDP estimates"):
            mospi_gdp.newest_estimates(pd.DataFrame([row("2024-25", "New Estimates", "7.2")]))

    def test_every_adapter_can_be_loaded(self):
        for name in MODULES:
            with self.subTest(adapter=name):
                adapter = importlib.import_module(f"pipeline.sources.{name}")
                for step in ("fetch", "tidy", "register"):
                    self.assertTrue(callable(getattr(adapter, step)))

    def test_state_figures_cover_every_state_and_agree_with_the_national_ones(self):
        def table(name):
            return pd.read_parquet(catalog.ROOT / "data/tidy" / f"{name}.parquet")
        survey = [
            ("plfs_api_states", "plfs_api_pay", {"metric": "regular_pay"}, {"sector": "rural + urban"},
             ["year", "gender"]),
            ("hces_api_states", "hces_api", {}, {"metric": "mpce"}, ["year", "sector", "imputation_type"]),
        ]
        for states, national, in_states, in_national, key in survey:
            with self.subTest(table=states):
                rows = table(states)
                for column, value in in_states.items():
                    rows = rows[rows[column].eq(value)]
                expected = table(national)
                for column, value in in_national.items():
                    expected = expected[expected[column].eq(value)]
                self.assertTrue(rows.groupby(key).state.nunique().eq(37).all())
                india = rows[rows.state.eq("All India")].set_index(key).value
                self.assertEqual(india.to_dict(), expected.set_index(key).value.loc[india.index].to_dict())

    def test_tables_have_rows_and_no_duplicates(self):
        for path in sorted((catalog.ROOT / "data/tidy").glob("*.parquet")):
            with self.subTest(table=path.name):
                table = pd.read_parquet(path)
                self.assertFalse(table.empty)
                self.assertFalse(table.duplicated().any())


if __name__ == "__main__":
    unittest.main()
