import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from app import GolfIQApp
from calculations.drills import DRILL_LIBRARY, get_drill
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

    def test_every_triggered_category_returns_two_or_three_complete_drills(self):
        expected_drills = {
            "putting": ["short-putt-gate", "lag-putt-ladder"],
            "driving": ["fairway-lane", "alignment-stick-routine"],
            "approach": [
                "approach-targets",
                "iron-contact-line",
                "carry-distance-ladder",
            ],
            "penalties": [
                "dispersion-corridor",
                "course-management-options",
                "alignment-stick-routine",
            ],
            "short_game": [
                "chip-landing-circle",
                "pitch-distance-ladder",
                "up-and-down-challenge",
            ],
            "bunker_play": ["bunker-entry-line", "bunker-distance-zones"],
        }
        for rule_id, rule in RECOMMENDATION_RULES.items():
            failing_value = (
                rule.threshold + 0.5
                if rule.operator == ">"
                else rule.threshold - 0.5
            )
            evaluation = generate_recommendations(
                statistics_with(rule_id, failing_value, rule.minimum_sample_size)
            )["evaluations"][rule_id]
            self.assertIn(len(evaluation["practice_drills"]), (2, 3))
            self.assertEqual(
                [drill["drill_id"] for drill in evaluation["practice_drills"]],
                expected_drills[rule_id],
            )
            for drill in evaluation["practice_drills"]:
                self.assertTrue(drill["name"])
                self.assertTrue(drill["performance_category"])
                self.assertTrue(drill["purpose"])
                self.assertTrue(drill["equipment_required"])
                self.assertTrue(drill["instructions"])
                self.assertTrue(drill["suggested_repetitions_or_duration"])
                self.assertTrue(drill["measurable_objective"])
                self.assertTrue(drill["applicable_performance_patterns"])
            self.assertTrue(evaluation["why_recommended"])
            self.assertTrue(evaluation["potential_factors"])

    def test_driving_drills_and_possible_causes_account_for_handedness(self):
        right_miss_rounds = [
            valid_round(
                index,
                fairways_hit=2,
                fairway_opportunities=10,
                fairways_missed_left=1,
                fairways_missed_right=6,
                fairways_missed_other=1,
                ball_flight="slice",
            )
            for index in range(1, 4)
        ]
        right_stats = calculate_statistics(right_miss_rounds)
        right_evaluation = generate_recommendations(
            right_stats,
            golfer_handedness="right",
        )["evaluations"]["driving"]
        self.assertEqual(
            right_stats["directional_patterns"]["fairway_misses"]["dominant_direction"],
            "right",
        )
        self.assertEqual(
            [drill["drill_id"] for drill in right_evaluation["practice_drills"]],
            ["alignment-stick-routine", "clubface-start-line", "swing-path-window"],
        )
        self.assertTrue(any("right-handed" in factor and "slice" in factor for factor in right_evaluation["potential_factors"]))
        self.assertTrue(any("not a diagnosis" in factor for factor in right_evaluation["potential_factors"]))

        left_miss_rounds = [
            valid_round(
                index,
                fairways_hit=2,
                fairway_opportunities=10,
                fairways_missed_left=6,
                fairways_missed_right=1,
                fairways_missed_other=1,
                ball_flight="hook",
            )
            for index in range(1, 4)
        ]
        left_evaluation = generate_recommendations(
            calculate_statistics(left_miss_rounds),
            golfer_handedness="left",
        )["evaluations"]["driving"]
        self.assertEqual(
            [drill["drill_id"] for drill in left_evaluation["practice_drills"]],
            ["alignment-stick-routine", "clubface-start-line"],
        )
        self.assertTrue(any("left-handed" in factor and "hook" in factor for factor in left_evaluation["potential_factors"]))

    def test_missing_and_balanced_direction_data_use_general_driving_drills(self):
        missing_direction_rounds = [
            valid_round(index, fairways_hit=2, fairway_opportunities=10)
            for index in range(1, 4)
        ]
        missing = generate_recommendations(
            calculate_statistics(missing_direction_rounds)
        )["evaluations"]["driving"]
        self.assertIn("insufficient", missing["performance_pattern"].lower())
        self.assertEqual(
            missing["practice_drills"][0]["drill_id"],
            "fairway-lane",
        )

        balanced_rounds = [
            valid_round(
                index,
                fairways_hit=2,
                fairway_opportunities=10,
                fairways_missed_left=2,
                fairways_missed_right=2,
                fairways_missed_other=4,
            )
            for index in range(1, 4)
        ]
        balanced = generate_recommendations(
            calculate_statistics(balanced_rounds)
        )["evaluations"]["driving"]
        self.assertIn("no single direction", balanced["performance_pattern"])
        self.assertEqual(
            balanced["practice_drills"][0]["drill_id"],
            "fairway-lane",
        )

    def test_short_and_long_approach_patterns_select_carry_drills(self):
        short_miss_rounds = [
            valid_round(
                index,
                greens_in_regulation=3,
                greens_missed_left=0,
                greens_missed_right=0,
                greens_missed_short=9,
                greens_missed_long=0,
                greens_missed_other=6,
            )
            for index in range(1, 4)
        ]
        short = generate_recommendations(
            calculate_statistics(short_miss_rounds)
        )["evaluations"]["approach"]
        self.assertIn("Dominant short", short["performance_pattern"])
        self.assertIn("carry-distance", short["potential_factors"][0])
        self.assertEqual(
            [drill["drill_id"] for drill in short["practice_drills"]],
            ["approach-targets", "carry-distance-ladder", "iron-contact-line"],
        )

        long_miss_rounds = [
            valid_round(
                index,
                greens_in_regulation=3,
                greens_missed_left=0,
                greens_missed_right=0,
                greens_missed_short=0,
                greens_missed_long=9,
                greens_missed_other=6,
            )
            for index in range(1, 4)
        ]
        long = generate_recommendations(
            calculate_statistics(long_miss_rounds)
        )["evaluations"]["approach"]
        self.assertIn("Dominant long", long["performance_pattern"])
        self.assertIn("club-selection", long["potential_factors"][0])
        self.assertEqual(
            [drill["drill_id"] for drill in long["practice_drills"]],
            [
                "club-selection-carry-check",
                "carry-distance-ladder",
                "course-management-options",
            ],
        )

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
            nav_buttons={},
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


class DrillVideoLinkTests(unittest.TestCase):
    def test_every_library_drill_has_complete_supported_video_metadata(self):
        from screens.improvement_coach import _is_supported_video_url

        self.assertTrue(DRILL_LIBRARY)
        self.assertEqual(
            len({drill.drill_id for drill in DRILL_LIBRARY}),
            len(DRILL_LIBRARY),
        )
        for drill in DRILL_LIBRARY:
            metadata = (
                drill.video_url,
                drill.video_title,
                drill.video_instructor,
                drill.video_metadata_checked_on,
                drill.video_match_type,
            )
            with self.subTest(drill=drill.drill_id):
                self.assertTrue(
                    all(isinstance(value, str) and value.strip() for value in metadata)
                )
                self.assertEqual(
                    drill.video_metadata_checked_on,
                    "2026-12-08",
                )
                self.assertIn(
                    drill.video_match_type,
                    {"demonstration", "related_instruction"},
                )
                self.assertTrue(_is_supported_video_url(drill.video_url))

    def test_every_drill_card_renders_and_opens_its_video_button(self):
        widgets = []

        class FakeWidget:
            def __init__(self, _parent, **kwargs):
                self.parent = _parent
                self.kwargs = kwargs
                widgets.append(self)

            def pack(self, **_kwargs):
                self.pack_kwargs = _kwargs
                return self

        coach = SimpleNamespace(winfo_toplevel=lambda: None)
        coach._launch_drill_video = lambda url: ImprovementCoachScreen._launch_drill_video(
            coach,
            url,
        )
        with (
            patch("screens.improvement_coach.ctk.CTkFrame", FakeWidget),
            patch("screens.improvement_coach.ctk.CTkLabel", FakeWidget),
            patch("screens.improvement_coach.ctk.CTkButton", FakeWidget),
            patch("screens.improvement_coach.font", return_value=None),
            patch("screens.improvement_coach.webbrowser.open_new_tab", return_value=True) as open_tab,
        ):
            for drill in DRILL_LIBRARY:
                widgets.clear()
                ImprovementCoachScreen._drill_card(
                    coach,
                    object(),
                    get_drill(drill.drill_id),
                )
                with self.subTest(drill=drill.drill_id):
                    video_button = next(
                        widget
                        for widget in widgets
                        if widget.kwargs.get("text") == "Watch Practice Video"
                    )
                    video_label = next(
                        widget
                        for widget in widgets
                        if widget.kwargs.get("text", "").startswith(
                            ("Exact drill demonstration:", "Related instruction:")
                        )
                    )
                    self.assertTrue(video_label.kwargs["text"].endswith(
                        f"({drill.video_instructor})"
                    ))
                    video_button.kwargs["command"]()
                    self.assertEqual(open_tab.call_args.args, (drill.video_url,))
            self.assertEqual(open_tab.call_count, len(DRILL_LIBRARY))

    def test_invalid_urls_and_browser_failures_are_reported(self):
        from screens.improvement_coach import _open_verified_video

        invalid_urls = (
            "http://www.youtube.com/watch?v=k9nN-FTM6eA",
            "https://youtube.com/watch?v=k9nN-FTM6eA",
            "https://www.youtube.com/results?search_query=golf",
            "https://www.youtube.com/watch?v=short",
            "https://www.youtube.com.evil.example/watch?v=k9nN-FTM6eA",
        )
        with patch("screens.improvement_coach.webbrowser.open_new_tab") as open_tab:
            for url in invalid_urls:
                with self.subTest(url=url), self.assertRaises(ValueError):
                    _open_verified_video(url)
            open_tab.assert_not_called()

        with patch(
            "screens.improvement_coach.webbrowser.open_new_tab",
            return_value=False,
        ):
            with self.assertRaisesRegex(OSError, "No browser"):
                _open_verified_video(DRILL_LIBRARY[0].video_url)

        coach = SimpleNamespace(winfo_toplevel=lambda: None)
        with (
            patch(
                "screens.improvement_coach.webbrowser.open_new_tab",
                side_effect=OSError("browser unavailable"),
            ),
            patch("screens.improvement_coach.messagebox.showerror") as showerror,
        ):
            ImprovementCoachScreen._launch_drill_video(
                coach,
                DRILL_LIBRARY[0].video_url,
            )
        self.assertEqual(showerror.call_count, 1)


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
                    handedness_var=SimpleNamespace(set=lambda _: None),
                    evaluations=[],
                )
                coach._evaluation_card = coach.evaluations.append
                coach._coach_overview = lambda _: None
                coach._next_round_focus_section = lambda *_: None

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

    def test_directional_drills_update_after_round_edits_and_deletions(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with Database(Path(temp_dir) / "direction-refresh.db") as database:
                database.save_user_preferences("right")
                round_ids = [
                    database.save_round(
                        valid_round(
                            index,
                            fairways_hit=2,
                            fairway_opportunities=10,
                            fairways_missed_left=1,
                            fairways_missed_right=6,
                            fairways_missed_other=1,
                            ball_flight="slice",
                        )
                    )
                    for index in range(1, 4)
                ]
                coach = SimpleNamespace(
                    content=SimpleNamespace(winfo_children=lambda: []),
                    database=database,
                    handedness_var=SimpleNamespace(set=lambda _: None),
                    evaluations=[],
                )
                coach._evaluation_card = coach.evaluations.append
                coach._coach_overview = lambda _: None
                coach._next_round_focus_section = lambda *_: None

                def driving_evaluation():
                    coach.evaluations.clear()
                    ImprovementCoachScreen.refresh(coach)
                    return next(
                        item for item in coach.evaluations
                        if item["metric_key"] == "fairway_accuracy_pct"
                    )

                right = driving_evaluation()
                self.assertIn("Dominant right-side", right["performance_pattern"])
                self.assertEqual(
                    right["practice_drills"][0]["drill_id"],
                    "alignment-stick-routine",
                )
                self.assertTrue(any("right-handed" in factor for factor in right["potential_factors"]))

                for index, round_id in enumerate(round_ids, start=1):
                    database.update_round(
                        round_id,
                        valid_round(
                            index,
                            fairways_hit=2,
                            fairway_opportunities=10,
                            fairways_missed_left=6,
                            fairways_missed_right=1,
                            fairways_missed_other=1,
                            ball_flight="hook",
                        ),
                    )
                left = driving_evaluation()
                self.assertIn("Dominant left-side", left["performance_pattern"])
                self.assertTrue(any("hook" in factor for factor in left["potential_factors"]))
                self.assertEqual(
                    [drill["drill_id"] for drill in left["practice_drills"]],
                    ["alignment-stick-routine", "clubface-start-line"],
                )

                database.delete_round(round_ids[0])
                insufficient = driving_evaluation()
                self.assertIn("insufficient", insufficient["performance_pattern"].lower())
                self.assertEqual(
                    insufficient["practice_drills"][0]["drill_id"],
                    "fairway-lane",
                )


if __name__ == "__main__":
    unittest.main()
