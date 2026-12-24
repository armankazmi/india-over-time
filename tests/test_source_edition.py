import unittest
from importlib import import_module

from analysis import two_decades
from pipeline.sources import MODULES


class FixedPeriodTests(unittest.TestCase):
    def test_post_window_reading_is_context(self):
        series = dict.fromkeys(two_decades.EARLIER, 10.0)
        series.update(dict.fromkeys(two_decades.LATER, 11.0))
        series[two_decades.RECENT_UPDATE[0]] = 2.0

        result = two_decades._metric(
            "synthetic", "Synthetic index", series, stat=two_decades._mean,
            unit="pp", basis="FY", classification="Directly comparable",
            desirable="higher", sources=[],
        )

        self.assertEqual(result["delta"], 1.0)
        self.assertEqual(result["label"], "Later period higher")
        self.assertEqual(result["recent_update"][0]["value"], 2.0)
        self.assertEqual(result["recent_update_assessment"]["classification"], "Declining")

    def test_forecast_is_shown_but_does_not_set_the_latest_movement(self):
        years = [*two_decades.EARLIER, *two_decades.LATER]
        series = [[year, 10.0] for year in years] + [[2025, 12.0], [2026, 5.0]]
        metrics = {"X": {"name": "Synthetic index", "projection_from": 2026,
                         "series": dict.fromkeys(("IND", *two_decades.PEERS), series)}}

        result = two_decades._peer_metric(metrics, "X", "higher")

        self.assertEqual([row["forecast"] for row in result["recent_update"]], [False, True])
        self.assertEqual(result["recent_update_assessment"]["to"]["period"], "CY2025")
        self.assertEqual(result["recent_update_assessment"]["classification"], "Improving")

    def test_coverage_shortfall_leaves_period_unscored(self):
        series = dict.fromkeys(two_decades.EARLIER, 10.0)
        series[two_decades.LATER[0]] = 11.0

        result = two_decades._fixed_period(series, two_decades._mean, "pp", "FY")

        self.assertIsNone(result["delta"])
        self.assertEqual(result["label"], "Not sufficiently comparable")


class AdapterTests(unittest.TestCase):
    def test_shipped_adapters_can_load_without_publisher_data(self):
        for name in MODULES:
            with self.subTest(name=name):
                adapter = import_module(f"pipeline.sources.{name}")
                for step in ("fetch", "tidy", "register"):
                    self.assertTrue(callable(getattr(adapter, step)))
