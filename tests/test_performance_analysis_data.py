"""Trend, chart-series, history, and missing-data checks for analysis views."""

import tempfile
import unittest
from pathlib import Path

from calculations.statistics import calculate_statistics
from database import Database
from screens.dashboard import CATEGORY_METRICS
from screens.performance_analysis import ANALYSIS_CATEGORY_METRICS, PerformanceAnalysisScreen
from screens.performance_analysis_data import build_analysis_view


def record(index, *, score=90, **overrides):
    values = {
        "id": f"round-{index}",
        "round_date": f"2026-10-{index + 1:02}",
        "holes_played": 18,
        "gross_score": score,
        "penalties": {},
    }
    values.update(overrides)
    return values


class PerformanceAnalysisDataTests(unittest.TestCase):
    def test_putting_labels_match_rate_and_count_metrics(self):
        putting_metrics = dict(dict(ANALYSIS_CATEGORY_METRICS)["Putting"])
        self.assertEqual(putting_metrics["Three-or-more-putt rate"], "three_putt_pct")
        self.assertEqual(putting_metrics["Three-or-more-putt holes"], "three_plus_putt_holes")
        dashboard_putting = {
            label: (key, is_count)
            for label, key, is_count in dict(CATEGORY_METRICS)["Putting"]
        }
        self.assertEqual(
            dashboard_putting["Three-or-more-putt rate"],
            ("three_putt_pct", False),
        )
        self.assertEqual(
            dashboard_putting["Three-or-more-putt holes"],
            ("three_plus_putt_holes", True),
        )

        metrics = calculate_statistics([record(
            0,
            zero_putt_holes=0,
            one_putt_holes=3,
            two_putt_holes=12,
            three_plus_putt_holes=3,
        )])["metrics"]
        rate = metrics[putting_metrics["Three-or-more-putt rate"]]
        count = metrics[putting_metrics["Three-or-more-putt holes"]]
        self.assertEqual(
            PerformanceAnalysisScreen._format_metric(rate["value"], rate["unit"]),
            "16.7%",
        )
        self.assertEqual(
            PerformanceAnalysisScreen._format_metric(count["value"], count["unit"]),
            "3 holes",
        )

    def test_empty_history_and_unmeasured_clubs_remain_empty(self):
        view = build_analysis_view([], [{
            "club_name": "Driver", "average_distance_yd": None, "longest_distance_yd": None,
        }])
        self.assertTrue(view["is_empty"])
        self.assertEqual(view["comparisons"], [])
        self.assertEqual(view["club_distances"], [])
        self.assertEqual(view["charts"]["score_per_hole"]["observations"], [])

    def test_chart_series_use_calculation_module_normalization_and_units(self):
        rounds = [
            record(0, score=45, holes_played=9, total_putts=18,
                   average_driving_distance_yd=200, measured_drives=2,
                   fairways_hit=3, fairway_opportunities=6, greens_in_regulation=5),
            record(1, score=90, total_putts=36, average_driving_distance_yd=300,
                   measured_drives=1, fairways_hit=7, fairway_opportunities=14,
                   greens_in_regulation=12),
        ]
        view = build_analysis_view(rounds, [])
        charts = view["charts"]
        score_series = charts["score_per_hole"]["observations"]
        self.assertEqual([item["value"] for item in score_series], [5, 5])
        self.assertEqual(charts["score_per_hole"]["unit"], "strokes/hole")
        self.assertEqual([item["value"] for item in charts["driving_average_yd"]["observations"]], [200, 300])
        self.assertEqual(charts["driving_average_yd"]["unit"], "yd")
        self.assertEqual([item["value"] for item in charts["fairway_accuracy_pct"]["observations"]], [50, 50])
        self.assertEqual(charts["gir_pct"]["unit"], "%")

    def test_missing_zero_denominator_and_zero_values_are_handled_per_metric(self):
        rounds = [
            record(0, fairways_hit=0, fairway_opportunities=0,
                   up_and_down_successes=0, up_and_down_attempts=0,
                   total_putts=0, greens_in_regulation=0),
            record(1),
        ]
        view = build_analysis_view(rounds, [])
        series = view["charts"]
        self.assertEqual([item["value"] for item in series["putts_per_hole"]["observations"]], [0])
        self.assertEqual(series["fairway_accuracy_pct"]["observations"], [])
        self.assertEqual(series["up_and_down_pct"]["observations"], [])
        self.assertEqual(len(series["gir_pct"]["observations"]), 1)

    def test_trend_windows_are_nonoverlapping_and_insufficient_is_explicit(self):
        rounds = [record(i, score=(9 - i) * 18) for i in range(8)]
        view = build_analysis_view(rounds, [])
        trend = view["trends"]["score_per_hole"]
        self.assertEqual(trend["direction"], "decreasing")
        self.assertEqual(trend["previous_observations"], 3)
        self.assertEqual(trend["recent_observations"], 5)
        self.assertEqual(trend["previous_mean"], 8)
        self.assertEqual(trend["recent_mean"], 4)

        insufficient = build_analysis_view(rounds[:7], [])["trends"]["score_per_hole"]
        self.assertEqual(insufficient["direction"], "insufficient_data")
        self.assertIsNone(insufficient["recent_mean"])
        self.assertEqual(insufficient["previous_observations"], 2)

    def test_historical_round_comparisons_are_newest_first_and_missing_is_none(self):
        rounds = [record(i, score=80 + i, total_putts=None if i == 2 else 36) for i in range(12)]
        view = build_analysis_view(rounds, [])
        comparisons = view["comparisons"]
        self.assertEqual(len(comparisons), 10)
        self.assertEqual(comparisons[0]["round"]["id"], "round-11")
        self.assertEqual(comparisons[-1]["round"]["id"], "round-2")
        self.assertIsNone(next(item for item in comparisons if item["round"]["id"] == "round-2")["putts_per_hole"])

    def test_actual_database_records_refresh_after_save_edit_delete(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with Database(Path(temp_dir) / "analysis.db") as db:
                original = {"round_date": "2026-11-01", "holes_played": 18, "gross_score": 90,
                            "total_putts": 36, "greens_in_regulation": 12}
                round_id = db.save_round(original)
                self.assertEqual(build_analysis_view(db.list_rounds(), db.get_club_distances())["charts"]["score_per_hole"]["observations"][0]["value"], 5)
                db.update_round(round_id, {**original, "gross_score": 100})
                self.assertAlmostEqual(build_analysis_view(db.list_rounds(), [])["charts"]["score_per_hole"]["observations"][0]["value"], 100 / 18)
                db.delete_round(round_id)
                self.assertTrue(build_analysis_view(db.list_rounds(), [])["is_empty"])


if __name__ == "__main__":
    unittest.main()
