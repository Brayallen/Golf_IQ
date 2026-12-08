"""Validation examples for Section 4 aggregates and Section 9 calculations."""

import unittest
from pathlib import Path
import tempfile

from calculations.statistics import (
    DirectionalTendencyRule,
    calculate_statistics,
    calculate_trends,
    summarize_club_distances,
)
from database import Database


def make_round(round_id, *, date, holes=18, score=90, **values):
    record = {
        "id": round_id,
        "round_date": date,
        "holes_played": holes,
        "gross_score": score,
        "penalties": {},
    }
    record.update(values)
    return record


class StatisticsTests(unittest.TestCase):
    def metric(self, result, name):
        return result["metrics"][name]

    def test_section_9_known_calculation_examples(self):
        rounds = [
            make_round(
                "a", date="2026-01-01", score=80, total_putts=36,
                fairways_hit=7, fairway_opportunities=14,
                greens_in_regulation=12, three_plus_putt_holes=3,
                average_driving_distance_yd=200, measured_drives=2,
                up_and_down_successes=4, up_and_down_attempts=10,
                sand_saves=3, bunker_visits=5,
                penalties={"water": 2, "out_of_bounds": 0, "lost_ball": 0, "other": 0},
            ),
            make_round("b", date="2026-01-02", score=86),
            make_round("c", date="2026-01-03", score=90),
            make_round("d", date="2026-01-04", holes=9, score=45),
            make_round("e", date="2026-01-05", score=90, average_driving_distance_yd=300, measured_drives=1,
                       penalties={"water": 1, "out_of_bounds": 1, "lost_ball": 1, "other": 1}),
            make_round("f", date="2026-01-06", score=90,
                       penalties={"water": 0, "out_of_bounds": 0, "lost_ball": 0, "other": 0}),
        ]
        result = calculate_statistics(rounds)
        self.assertAlmostEqual(self.metric(result, "score_18_hole")["value"], 87.2)
        self.assertEqual(self.metric(result, "score_18_hole")["sample_size"], 5)
        self.assertAlmostEqual(self.metric(result, "putts_per_hole")["value"], 2.0)
        self.assertEqual(self.metric(result, "putts_per_hole")["sample_size"], 18)
        self.assertAlmostEqual(self.metric(result, "fairway_accuracy_pct")["value"], 50.0)
        self.assertAlmostEqual(self.metric(result, "gir_pct")["value"], 100 * 12 / 18)
        self.assertAlmostEqual(self.metric(result, "three_putt_pct")["value"], 100 * 3 / 18)
        self.assertAlmostEqual(self.metric(result, "driving_average_yd")["value"], 700 / 3)
        self.assertEqual(self.metric(result, "driving_average_yd")["sample_size"], 3)
        self.assertAlmostEqual(self.metric(result, "up_and_down_pct")["value"], 40.0)
        self.assertAlmostEqual(self.metric(result, "sand_save_pct")["value"], 60.0)
        self.assertEqual(self.metric(result, "penalties_per_18_hole_round")["value"], 2.0)
        self.assertEqual(self.metric(result, "penalties_per_hole")["value"], 1 / 9)
        self.assertEqual(self.metric(result, "penalties_18_hole_equivalent")["value"], 2.0)

    def test_section_9_18_hole_score_average(self):
        rounds = [make_round(str(i), date=f"2026-02-0{i+1}", score=score) for i, score in enumerate((80, 86, 90))]
        metric = self.metric(calculate_statistics(rounds), "score_18_hole")
        self.assertAlmostEqual(metric["value"], 85.33333333333333)
        self.assertEqual(metric["sample_size"], 3)

    def test_mixed_length_score_normalization(self):
        rounds = [make_round("9", date="2026-03-01", holes=9, score=45),
                  make_round("18", date="2026-03-02", holes=18, score=90)]
        result = calculate_statistics(rounds)["metrics"]
        self.assertEqual(result["score_9_hole"]["value"], 45)
        self.assertEqual(result["score_18_hole"]["value"], 90)
        self.assertEqual(result["score_per_hole"]["value"], 5)
        self.assertEqual(result["score_18_hole_equivalent"]["value"], 90)

    def test_missing_values_and_recorded_zero_are_distinct(self):
        result = calculate_statistics([
            make_round("missing", date="2026-04-01", total_putts=None),
            make_round("zero", date="2026-04-02", total_putts=0),
        ])
        putts = self.metric(result, "putts_per_hole")
        self.assertEqual(putts["value"], 0)
        self.assertEqual(putts["sample_size"], 18)
        self.assertEqual(self.metric(result, "putts_per_18_hole_round")["sample_size"], 1)
        self.assertEqual(self.metric(result, "fairway_accuracy_pct")["value"], None)

    def test_zero_denominators_are_unavailable_not_zero_percent(self):
        result = calculate_statistics([make_round(
            "zero-denoms", date="2026-05-01", fairways_hit=0, fairway_opportunities=0,
            up_and_down_successes=0, up_and_down_attempts=0, sand_saves=0, bunker_visits=0,
        )])
        for name in ("fairway_accuracy_pct", "up_and_down_pct", "sand_save_pct"):
            self.assertIsNone(self.metric(result, name)["value"])
            self.assertEqual(self.metric(result, name)["sample_size"], 0)

    def test_penalty_blanks_are_excluded_and_recorded_zero_counts(self):
        result = calculate_statistics([
            make_round("blank", date="2026-06-01"),
            make_round("zero", date="2026-06-02", penalties={"water": 0, "out_of_bounds": 0, "lost_ball": 0, "other": 0}),
        ])
        self.assertEqual(self.metric(result, "penalties_per_18_hole_round")["value"], 0)
        self.assertEqual(self.metric(result, "penalties_per_18_hole_round")["sample_size"], 1)

    def test_trend_uses_nonoverlapping_five_observation_windows(self):
        observations = [9, 8, 7, 6, 5, 4, 3, 2]
        rounds = [make_round(str(i), date=f"2026-07-{i+1:02}", holes=9, score=value * 9)
                  for i, value in enumerate(observations)]
        trend = calculate_trends(rounds)["score_per_hole"]
        self.assertEqual(trend["direction"], "decreasing")
        self.assertEqual(trend["previous_observations"], 3)
        self.assertEqual(trend["recent_observations"], 5)
        self.assertEqual(trend["previous_mean"], 8)
        self.assertEqual(trend["recent_mean"], 4)

    def test_trends_report_insufficient_data_until_both_windows_have_three(self):
        rounds = [make_round(str(i), date=f"2026-08-{i+1:02}", score=80 + i) for i in range(7)]
        trend = calculate_trends(rounds)["score_per_hole"]
        self.assertEqual(trend["direction"], "insufficient_data")
        self.assertIsNone(trend["recent_mean"])
        self.assertEqual(trend["previous_observations"], 2)
        self.assertEqual(trend["recent_observations"], 5)

    def test_trend_orders_database_descending_records_chronologically(self):
        rounds = [make_round(str(i), date=f"2026-09-{i+1:02}", score=90 - i) for i in reversed(range(8))]
        trend = calculate_trends(rounds)["score_per_hole"]
        self.assertEqual(trend["direction"], "decreasing")

    def test_club_distance_summary_is_separate_and_keeps_missing_values(self):
        result = summarize_club_distances([
            {"club_name": "Driver", "average_distance_yd": 225.5, "longest_distance_yd": 260.0},
            {"club_name": "3-wood", "average_distance_yd": None, "longest_distance_yd": None},
        ])
        self.assertEqual(result["Driver"]["average_distance"]["value"], 225.5)
        self.assertEqual(result["Driver"]["average_distance"]["unit"], "yd")
        self.assertIsNone(result["3-wood"]["longest_distance"]["value"])

    def test_database_list_rounds_records_feed_calculations_directly(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with Database(Path(temp_dir) / "golf.db") as db:
                db.save_round(
                    {"round_date": "2026-10-01", "holes_played": 18, "gross_score": 90,
                     "total_putts": 36, "fairways_hit": 7, "fairway_opportunities": 14,
                     "greens_in_regulation": 12},
                    {"water": 1, "out_of_bounds": 1, "lost_ball": 0, "other": 0},
                )
                metrics = calculate_statistics(db.list_rounds())["metrics"]
                self.assertEqual(metrics["score_18_hole"]["value"], 90)
                self.assertEqual(metrics["putts_per_hole"]["value"], 2)
                self.assertAlmostEqual(metrics["fairway_accuracy_pct"]["value"], 50)
                self.assertAlmostEqual(metrics["gir_pct"]["value"], 100 * 12 / 18)
                self.assertEqual(metrics["penalties_per_18_hole_round"]["value"], 2)

    def test_directional_percentages_use_only_complete_breakdowns(self):
        complete = [
            make_round(
                str(index),
                date=f"2026-11-0{index}",
                fairway_opportunities=10,
                fairways_hit=6,
                fairways_missed_left=1,
                fairways_missed_right=3,
                fairways_missed_other=0,
            )
            for index in range(1, 4)
        ]
        incomplete = make_round(
            "partial",
            date="2026-11-04",
            fairway_opportunities=10,
            fairways_hit=6,
            fairways_missed_left=1,
        )
        summary = calculate_statistics([*complete, incomplete])["directional_patterns"]["fairway_misses"]
        self.assertEqual(summary["complete_rounds"], 3)
        self.assertEqual(summary["sample_size"], 12)
        self.assertAlmostEqual(summary["percentages"]["right"], 75.0)
        self.assertEqual(summary["dominant_direction"], "right")
        self.assertEqual(summary["status"], "direction_identified")

    def test_directional_tendencies_report_insufficient_and_balanced_samples(self):
        two_rounds = [
            make_round(
                str(index),
                date=f"2026-11-1{index}",
                fairway_opportunities=10,
                fairways_hit=6,
                fairways_missed_left=1,
                fairways_missed_right=2,
                fairways_missed_other=1,
            )
            for index in range(1, 3)
        ]
        insufficient = calculate_statistics(two_rounds)["directional_patterns"]["fairway_misses"]
        self.assertEqual(insufficient["complete_rounds"], 2)
        self.assertEqual(insufficient["sample_size"], 8)
        self.assertEqual(insufficient["status"], "insufficient_data")
        self.assertEqual(insufficient["message"], "Not enough data yet")

        balanced_rounds = [
            make_round(
                str(index),
                date=f"2026-11-2{index}",
                fairway_opportunities=10,
                fairways_hit=6,
                fairways_missed_left=1,
                fairways_missed_right=1,
                fairways_missed_other=2,
            )
            for index in range(1, 4)
        ]
        balanced = calculate_statistics(balanced_rounds)["directional_patterns"]["fairway_misses"]
        self.assertEqual(balanced["status"], "balanced")
        self.assertIsNone(balanced["dominant_direction"])

    def test_directional_rules_are_configurable_and_missing_values_stay_missing(self):
        records = [
            make_round(
                str(index),
                date=f"2026-12-0{index}",
                fairway_opportunities=10,
                fairways_hit=7,
                fairways_missed_left=1,
                fairways_missed_right=2,
                fairways_missed_other=0,
                ball_flight="slice" if index == 1 else None,
            )
            for index in range(1, 3)
        ]
        custom_rule = DirectionalTendencyRule(
            minimum_complete_rounds=2,
            minimum_classified_misses=5,
            dominant_share_pct=60.0,
            minimum_lead_pct=20.0,
        )
        result = calculate_statistics(
            records,
            directional_rules={
                "fairway_misses": custom_rule,
            },
        )
        tendency = result["directional_patterns"]["fairway_misses"]
        self.assertEqual(tendency["dominant_direction"], "right")
        self.assertEqual(tendency["minimum_sample_size"], 5)
        self.assertEqual(result["ball_flight"]["sample_size"], 1)
        self.assertEqual(result["ball_flight"]["common_flight"], "slice")
        self.assertIsNone(result["directional_patterns"]["green_misses"]["percentages"]["short"])


if __name__ == "__main__":
    unittest.main()
