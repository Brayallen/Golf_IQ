import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from app import GolfIQApp
from calculations.recommendations import (
    RECOMMENDATION_RULES,
    generate_recommendations,
)
from calculations.statistics import calculate_statistics
from database import Database
from screens.improvement_coach import ImprovementCoachScreen


def statistics_with(rule_id, value, sample_size):
    statistics = calculate_statistics([])
    metrics = {key: dict(metric) for key, metric in statistics["metrics"].items()}
    rule = RECOMMENDATION_RULES[rule_id]
    metrics[rule.metric_key]["value"] = value
    for index, key in enumerate(rule.sample_metric_keys):
        metrics[key]["sample_size"] = sample_size if index == 0 else 0
    return {**statistics, "metrics": metrics}


def valid_round(round_number, **values):
    record = {
        "round_date": f"2026-12-0{round_number}",
        "holes_played": 18,
        "gross_score": 90,
    }
    record.update(values)
    return record


class RecommendationRuleTests(unittest.TestCase):
    def test_exact_thresholds_and_values_on_either_side(self):
        for rule_id, rule in RECOMMENDATION_RULES.items():
            cases = (
                (rule.threshold, "no_recommendation"),
                (
                    rule.threshold + 0.1 if rule.operator == ">" else rule.threshold - 0.1,
                    "recommendation",
                ),
                (
                    rule.threshold - 0.1 if rule.operator == ">" else rule.threshold + 0.1,
                    "no_recommendation",
                ),
            )
            for value, expected_status in cases:
                with self.subTest(rule=rule_id, value=value):
                    result = generate_recommendations(
                        statistics_with(rule_id, value, rule.minimum_sample_size)
                    )
                    evaluation = result["evaluations"][rule_id]
                    self.assertEqual(evaluation["recommendation_status"], expected_status)
                    self.assertEqual(evaluation["threshold"], rule.threshold)
                    self.assertEqual(evaluation["sample_size"], rule.minimum_sample_size)
                    self.assertEqual(evaluation["minimum_sample_size"], rule.minimum_sample_size)

    def test_sample_immediately_below_and_at_minimum_for_every_rule(self):
        for rule_id, rule in RECOMMENDATION_RULES.items():
            failing_value = (
                rule.threshold + 1 if rule.operator == ">" else rule.threshold - 1
            )
            with self.subTest(rule=rule_id, sample="below minimum"):
                below = generate_recommendations(
                    statistics_with(
                        rule_id,
                        failing_value,
                        rule.minimum_sample_size - 1,
                    )
                )["evaluations"][rule_id]
                self.assertEqual(
                    below["recommendation_status"],
                    "insufficient_data",
                )
                self.assertEqual(below["message"], "Not enough data yet")
                self.assertIsNone(below["practice_recommendation"])

            with self.subTest(rule=rule_id, sample="at minimum"):
                at_minimum = generate_recommendations(
                    statistics_with(
                        rule_id,
                        failing_value,
                        rule.minimum_sample_size,
                    )
                )["evaluations"][rule_id]
                self.assertEqual(at_minimum["recommendation_status"], "recommendation")
                self.assertIsNotNone(at_minimum["practice_recommendation"])

    def test_missing_values_never_trigger_and_insufficient_sample_is_reported(self):
        for rule_id, rule in RECOMMENDATION_RULES.items():
            missing = generate_recommendations(
                statistics_with(rule_id, None, rule.minimum_sample_size - 1)
            )["evaluations"][rule_id]
            self.assertEqual(missing["recommendation_status"], "insufficient_data")
            self.assertEqual(missing["message"], "Not enough data yet")
            self.assertIsNone(missing["practice_recommendation"])

        empty_result = generate_recommendations(calculate_statistics([]))
        self.assertFalse(empty_result["has_recommendations"])
        for evaluation in empty_result["evaluations"].values():
            self.assertIsNone(evaluation["value"])
            self.assertEqual(evaluation["sample_size"], 0)
            self.assertEqual(evaluation["recommendation_status"], "insufficient_data")
            self.assertEqual(evaluation["message"], "Not enough data yet")

    def test_zero_denominators_are_unavailable_and_never_recommended(self):
        metrics = calculate_statistics(
            [
                valid_round(
                    1,
                    fairways_hit=0,
                    fairway_opportunities=0,
                    up_and_down_attempts=0,
                    up_and_down_successes=0,
                    bunker_visits=0,
                    sand_saves=0,
                )
            ]
        )
        result = generate_recommendations(metrics)
        for rule_id in ("driving", "short_game", "bunker_play"):
            evaluation = result["evaluations"][rule_id]
            self.assertIsNone(evaluation["value"])
            self.assertEqual(evaluation["recommendation_status"], "insufficient_data")
            self.assertIsNone(evaluation["practice_recommendation"])

    def test_missing_value_at_sufficient_sample_is_unavailable_not_recommended(self):
        for rule_id, rule in RECOMMENDATION_RULES.items():
            evaluation = generate_recommendations(
                statistics_with(rule_id, None, rule.minimum_sample_size)
            )["evaluations"][rule_id]
            self.assertEqual(evaluation["recommendation_status"], "unavailable")
            self.assertEqual(evaluation["value_display"], "N/A")
            self.assertEqual(evaluation["message"], "N/A")
            self.assertIsNone(evaluation["practice_recommendation"])

    def test_multiple_recommendations_and_no_recommendations(self):
        failing = {
            rule_id: (
                rule.threshold + 0.5
                if rule.operator == ">"
                else rule.threshold - 0.5
            )
            for rule_id, rule in RECOMMENDATION_RULES.items()
        }
        metrics = calculate_statistics([])["metrics"]
        metrics = {key: dict(metric) for key, metric in metrics.items()}
        for rule_id, rule in RECOMMENDATION_RULES.items():
            metrics[rule.metric_key]["value"] = failing[rule_id]
            metrics[rule.sample_metric_keys[0]]["sample_size"] = rule.minimum_sample_size
        all_triggered = generate_recommendations({"metrics": metrics})
        self.assertTrue(all_triggered["has_recommendations"])
        self.assertEqual(len(all_triggered["recommendations"]), len(RECOMMENDATION_RULES))

        for rule in RECOMMENDATION_RULES.values():
            metrics[rule.metric_key]["value"] = rule.threshold
        none_triggered = generate_recommendations({"metrics": metrics})
        self.assertFalse(none_triggered["has_recommendations"])
        self.assertEqual(none_triggered["recommendations"], [])

    def test_rule_configuration_can_override_threshold_and_minimum(self):
        configured_rule = replace(
            RECOMMENDATION_RULES["putting"],
            threshold=1.5,
            minimum_sample_size=2,
        )
        result = generate_recommendations(
            statistics_with("putting", 1.6, 2),
            rules={"putting": configured_rule},
        )
        evaluation = result["evaluations"]["putting"]
        self.assertEqual(evaluation["threshold"], 1.5)
        self.assertEqual(evaluation["minimum_sample_size"], 2)
        self.assertEqual(evaluation["recommendation_status"], "recommendation")
        self.assertEqual(evaluation["threshold_display"], "> 1.5 putts/hole")

    def test_rejects_malformed_calculation_values(self):
        with self.assertRaisesRegex(ValueError, "must be finite"):
            generate_recommendations(statistics_with("putting", float("nan"), 3))
        with self.assertRaisesRegex(ValueError, "metrics mapping"):
            generate_recommendations({})

    def test_screen_navigation_injects_shared_database(self):
        created = {}

        class FakeCoachScreen:
            def __init__(self, master, database):
                created["master"] = master
                created["database"] = database

            def pack(self, **kwargs):
                created["pack_options"] = kwargs

        shared_database = object()
        content = object()
        app_stub = SimpleNamespace(
            current_screen=None,
            content=content,
            database=shared_database,
        )
        with (
            patch("app.ImprovementCoachScreen", FakeCoachScreen),
            patch.dict(
                GolfIQApp.SCREENS,
                {"Improvement Coach": FakeCoachScreen},
            ),
        ):
            GolfIQApp.show_screen(
                app_stub,
                GolfIQApp.SCREENS["Improvement Coach"],
            )

        self.assertIs(created["master"], content)
        self.assertIs(created["database"], shared_database)
        self.assertEqual(created["pack_options"], {"fill": "both", "expand": True})


class RecommendationCalculationIntegrationTests(unittest.TestCase):
    def test_coach_refresh_tracks_round_save_edit_and_delete(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with Database(Path(temp_dir) / "coach-refresh.db") as database:
                round_ids = [
                    database.save_round(valid_round(number, total_putts=40))
                    for number in range(1, 4)
                ]
                coach = SimpleNamespace(
                    content=SimpleNamespace(winfo_children=lambda: []),
                    database=database,
                    evaluations=[],
                )
                coach._evaluation_card = coach.evaluations.append

                def refresh_putting_evaluation():
                    coach.evaluations.clear()
                    ImprovementCoachScreen.refresh(coach)
                    return next(
                        item
                        for item in coach.evaluations
                        if item["metric_key"] == "putts_per_hole"
                    )

                triggered = refresh_putting_evaluation()
                self.assertAlmostEqual(triggered["value"], 120 / 54)
                self.assertEqual(triggered["sample_size"], 3)
                self.assertEqual(
                    triggered["recommendation_status"],
                    "recommendation",
                )
                self.assertIsNotNone(triggered["practice_recommendation"])

                for number, round_id in enumerate(round_ids, start=1):
                    database.update_round(
                        round_id,
                        valid_round(number, total_putts=36),
                    )
                not_triggered = refresh_putting_evaluation()
                self.assertEqual(not_triggered["value"], 2.0)
                self.assertEqual(
                    not_triggered["recommendation_status"],
                    "no_recommendation",
                )
                self.assertIsNone(not_triggered["practice_recommendation"])

                self.assertTrue(database.delete_round(round_ids[0]))
                insufficient = refresh_putting_evaluation()
                self.assertEqual(insufficient["sample_size"], 2)
                self.assertEqual(
                    insufficient["recommendation_status"],
                    "insufficient_data",
                )
                self.assertEqual(insufficient["message"], "Not enough data yet")

    def test_reuses_statistical_results_and_their_sample_sizes_from_database(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with Database(Path(temp_dir) / "recommendations.db") as database:
                for round_number in range(1, 4):
                    database.save_round(
                        valid_round(
                            round_number,
                            total_putts=39,
                            fairways_hit=2,
                            fairway_opportunities=10,
                            greens_in_regulation=0,
                            up_and_down_attempts=4,
                            up_and_down_successes=0,
                            bunker_visits=4,
                            sand_saves=0,
                        ),
                        {
                            "water": 2 if round_number == 1 else 1,
                            "out_of_bounds": 0,
                            "lost_ball": 0,
                            "other": 0,
                        },
                    )

                calculated = calculate_statistics(database.list_rounds())
                result = generate_recommendations(calculated)
                self.assertTrue(result["has_recommendations"])
                self.assertEqual(len(result["recommendations"]), 6)
                expected_samples = {
                    "putting": (3, "rounds with recorded putting"),
                    "driving": (30, "eligible fairway opportunities"),
                    "approach": (54, "holes with recorded GIR"),
                    "penalties": (3, "rounds with recorded penalties"),
                    "short_game": (12, "up-and-down attempts"),
                    "bunker_play": (12, "bunker visits"),
                }
                for rule_id, (sample_size, sample_unit) in expected_samples.items():
                    evaluation = result["evaluations"][rule_id]
                    self.assertEqual(evaluation["recommendation_status"], "recommendation")
                    self.assertEqual(evaluation["sample_size"], sample_size)
                    self.assertEqual(evaluation["sample_unit"], sample_unit)
                    self.assertTrue(evaluation["threshold_display"])
                    self.assertTrue(evaluation["practice_recommendation"])


if __name__ == "__main__":
    unittest.main()
