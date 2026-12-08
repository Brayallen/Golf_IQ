"""Tests for data-supported Next Round Focus priorities and screen parity."""

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from calculations.next_round_focus import build_next_round_focus
from calculations.recommendations import generate_recommendations
from calculations.statistics import calculate_statistics
from database import Database
from screens.dashboard import DashboardScreen
from screens.dashboard_data import build_dashboard_view
from screens.improvement_coach import ImprovementCoachScreen


ALL_CATEGORIES = {
    "putting",
    "driving",
    "approach",
    "penalties",
    "short_game",
    "bunker_play",
}


def make_round(
    index: int,
    categories: set[str] | None = None,
    *,
    holes: int = 18,
    driving_hits: int = 3,
    penalties: dict[str, int] | None = None,
    putts: int | None = None,
) -> dict:
    selected = categories or set()
    record = {
        "id": f"round-{index}",
        "round_date": f"2026-10-{index:02d}",
        "holes_played": holes,
        "gross_score": 90 if holes == 18 else 45,
        "penalties": {},
    }
    if "putting" in selected:
        three_putts = min(6, holes)
        total_putts = putts if putts is not None else 3 * three_putts + 2 * (holes - three_putts)
        record.update(
            total_putts=total_putts,
            zero_putt_holes=0,
            one_putt_holes=0,
            two_putt_holes=holes - three_putts,
            three_plus_putt_holes=three_putts,
        )
    if "driving" in selected:
        opportunities = 10
        missed = opportunities - driving_hits
        record.update(
            average_driving_distance_yd=210,
            measured_drives=10,
            fairways_hit=driving_hits,
            fairway_opportunities=opportunities,
            fairways_missed_left=0,
            fairways_missed_right=missed,
            fairways_missed_other=0,
        )
    if "approach" in selected:
        record.update(
            greens_in_regulation=3,
            greens_missed_left=0,
            greens_missed_right=0,
            greens_missed_short=9,
            greens_missed_long=0,
            greens_missed_other=holes - 12,
        )
    if "penalties" in selected:
        record["penalties"] = penalties or {
            "water": 2 if index == 1 else 1,
            "out_of_bounds": 0,
            "lost_ball": 0,
            "other": 0,
        }
    if "short_game" in selected:
        record.update(up_and_down_attempts=4, up_and_down_successes=0)
    if "bunker_play" in selected:
        record.update(bunker_visits=4, sand_saves=0)
    return record


def make_rounds(
    categories: set[str],
    *,
    count: int = 3,
    driving_hits_by_round: list[int] | None = None,
    penalties_by_round: list[dict[str, int]] | None = None,
) -> list[dict]:
    records = []
    for index in range(1, count + 1):
        hits = (
            driving_hits_by_round[index - 1]
            if driving_hits_by_round is not None
            else 3
        )
        penalty_record = (
            penalties_by_round[index - 1]
            if penalties_by_round is not None
            else None
        )
        records.append(
            make_round(
                index,
                categories,
                driving_hits=hits,
                penalties=penalty_record,
            )
        )
    return records


def focus_for(
    rounds: list[dict],
    *,
    golfer_handedness: str | None = None,
    club_distances: list[dict] | None = None,
) -> list[dict]:
    statistics = calculate_statistics(rounds)
    recommendations = generate_recommendations(
        statistics,
        golfer_handedness=golfer_handedness,
    )
    return build_next_round_focus(
        statistics,
        recommendations,
        rounds,
        club_distances or [],
    )


class NextRoundFocusCalculationTests(unittest.TestCase):
    def test_priority_uses_normalized_severity_sample_support_and_valid_trends(self):
        statistics = {
            "metrics": {
                "putts_per_hole": {"value": 2.42, "unit": "putts/hole"},
                "fairway_accuracy_pct": {"value": 30, "unit": "%"},
            },
            "trends": {},
        }
        evaluations = {
            "putting": {
                "recommendation_status": "recommendation",
                "value": 2.42,
                "threshold": 2.0,
                "threshold_operator": ">",
                "threshold_display": "2.0 putts/hole",
                "sample_size": 3,
                "minimum_sample_size": 3,
                "sample_unit": "rounds with recorded putting",
                "unit": "putts/hole",
            },
            "driving": {
                "recommendation_status": "recommendation",
                "value": 30,
                "threshold": 40,
                "threshold_operator": "<",
                "threshold_display": "40%",
                "sample_size": 20,
                "minimum_sample_size": 20,
                "sample_unit": "eligible fairway opportunities",
                "unit": "%",
            },
        }

        base_order = build_next_round_focus(
            statistics,
            {"evaluations": evaluations},
        )
        self.assertEqual(
            [point["category"] for point in base_order],
            ["driving", "putting"],
        )

        supported_trend = dict(statistics)
        supported_trend["trends"] = {
            "putts_per_hole": {
                "direction": "increasing",
                "recent_mean": 2.6,
                "previous_mean": 2.4,
                "recent_observations": 3,
                "previous_observations": 3,
                "unit": "putts/hole",
            }
        }
        trend_ranked = build_next_round_focus(
            supported_trend,
            {"evaluations": evaluations},
        )
        self.assertEqual(
            [point["category"] for point in trend_ranked],
            ["putting", "driving"],
        )
        self.assertIn("supported recent trend", trend_ranked[0]["why_selected"])

        tied_evaluations = {
            **evaluations,
            "putting": {
                **evaluations["putting"],
                "value": 2.5,
            },
        }
        tied_statistics = {
            **statistics,
            "metrics": {
                **statistics["metrics"],
                "putts_per_hole": {"value": 2.5, "unit": "putts/hole"},
            },
        }
        tie_order = build_next_round_focus(
            tied_statistics,
            {"evaluations": tied_evaluations},
        )
        self.assertEqual(
            [point["category"] for point in tie_order],
            ["putting", "driving"],
        )

        high_putting_sample = {
            **evaluations,
            "putting": {
                **evaluations["putting"],
                "value": 2.42,
                "sample_size": 6,
            },
        }
        high_support = build_next_round_focus(
            statistics,
            {"evaluations": high_putting_sample},
        )
        self.assertEqual(high_support[0]["category"], "putting")

    def test_empty_and_insufficient_data_produce_no_focus_points(self):
        empty_stats = calculate_statistics([])
        empty_recommendations = generate_recommendations(empty_stats)
        self.assertEqual(
            build_next_round_focus(empty_stats, empty_recommendations),
            [],
        )

        one_weak_round = make_rounds(ALL_CATEGORIES, count=1)
        self.assertEqual(focus_for(one_weak_round), [])

    def test_generates_one_two_or_at_most_three_distinct_focus_points(self):
        one = focus_for(make_rounds({"putting"}))
        self.assertEqual(len(one), 1)
        self.assertEqual(one[0]["category"], "putting")

        two = focus_for(make_rounds({"putting", "driving"}))
        self.assertEqual(len(two), 2)
        self.assertEqual(
            {point["category"] for point in two},
            {"putting", "driving"},
        )

        all_areas = make_rounds(ALL_CATEGORIES)
        three = focus_for(all_areas)
        self.assertEqual(len(three), 3)
        self.assertEqual(
            [point["priority"] for point in three],
            [1, 2, 3],
        )
        self.assertEqual(len({point["category"] for point in three}), 3)
        self.assertEqual(three, focus_for(all_areas))

    def test_putting_metrics_are_combined_into_one_priority(self):
        focus = focus_for(make_rounds({"putting"}))
        self.assertEqual(len(focus), 1)
        statistics = focus[0]["supporting_statistics"]
        self.assertTrue(
            any(item["label"] == "Three-or-more-putt rate" for item in statistics)
        )
        self.assertEqual(focus[0]["title"], "Prioritize pace on the greens")
        self.assertIn("manageable second putt", focus[0]["strategy"])

    def test_missing_values_and_recorded_zero_are_not_conflated(self):
        missing = [make_round(index, {"putting"}, putts=0) for index in range(1, 4)]
        for record in missing:
            record["total_putts"] = None
        self.assertEqual(focus_for(missing), [])

        recorded_zero = [make_round(index, {"putting"}, putts=0) for index in range(1, 4)]
        self.assertEqual(focus_for(recorded_zero), [])
        metric = calculate_statistics(recorded_zero)["metrics"]["putts_per_hole"]
        self.assertEqual(metric["value"], 0)
        self.assertEqual(metric["sample_size"], 54)

    def test_mixed_round_lengths_use_rate_based_goals(self):
        rounds = [
            make_round(index, {"putting", "penalties"}, holes=holes)
            for index, holes in ((1, 9), (2, 18), (3, 9))
        ]
        focus = focus_for(rounds)
        for point in focus:
            self.assertIn("9-hole or 18-hole rounds", point["goal"])
        penalty_focus = next(point for point in focus if point["category"] == "penalties")
        self.assertIn("strokes/hole", penalty_focus["goal"])
        self.assertNotIn("penalty strokes per 18-hole round", penalty_focus["goal"])

    def test_directional_misses_and_handedness_use_safe_target_guidance(self):
        rounds = make_rounds({"driving", "approach"})
        right_handed = focus_for(rounds, golfer_handedness="right")
        left_handed = focus_for(rounds, golfer_handedness="left")
        driving = next(point for point in right_handed if point["category"] == "driving")
        approach = next(point for point in right_handed if point["category"] == "approach")
        self.assertIn("right-side miss", driving["strategy"])
        self.assertEqual(approach["title"], "Take enough club")
        self.assertIn("short miss", approach["strategy"])
        self.assertEqual(
            {point["category"]: point["strategy"] for point in right_handed},
            {point["category"]: point["strategy"] for point in left_handed},
        )
        self.assertFalse(any(
            word in driving["strategy"].lower()
            for word in ("slice", "hook", "swing path", "clubface")
        ))

    def test_penalty_category_guidance_requires_a_complete_supported_pattern(self):
        penalties = [
            {"water": 0, "out_of_bounds": 2, "lost_ball": 0, "other": 0},
            {"water": 0, "out_of_bounds": 1, "lost_ball": 0, "other": 0},
            {"water": 0, "out_of_bounds": 1, "lost_ball": 0, "other": 0},
        ]
        focus = focus_for(
            make_rounds({"penalties"}, penalties_by_round=penalties)
        )
        penalty = next(point for point in focus if point["category"] == "penalties")
        self.assertIn("out of bounds", penalty["strategy"])
        self.assertTrue(any(
            item["label"] == "Most recorded penalty category"
            for item in penalty["supporting_statistics"]
        ))

        partial_records = make_rounds({"penalties"})
        partial_records[0]["penalties"] = {"water": 2}
        partial_focus = focus_for(partial_records)
        partial_penalty = next(
            point for point in partial_focus if point["category"] == "penalties"
        )
        self.assertNotIn("Most recorded penalty category", " ".join(
            item["label"] for item in partial_penalty["supporting_statistics"]
        ))

    def test_club_profile_is_context_only_and_not_assumed_to_be_carry(self):
        rounds = make_rounds({"approach"})
        profile = [
            {
                "club_name": "7-iron",
                "average_distance_yd": 150,
                "longest_distance_yd": 165,
            },
            {
                "club_name": "8-iron",
                "average_distance_yd": None,
                "longest_distance_yd": 145,
            },
        ]
        focus = focus_for(rounds, club_distances=profile)
        approach = focus[0]
        profile_stat = next(
            item for item in approach["supporting_statistics"]
            if item["label"] == "Recorded club-distance profile"
        )
        self.assertIn("2 clubs", profile_stat["value"])
        self.assertIn("yards", profile_stat["sample"])
        self.assertIn("does not identify distances as carry", approach["strategy"])

        without_profile = focus_for(rounds)
        self.assertFalse(any(
            item["label"] == "Recorded club-distance profile"
            for item in without_profile[0]["supporting_statistics"]
        ))

    def test_goals_reference_personal_baselines_instead_of_fixed_benchmarks(self):
        focus = focus_for(make_rounds({"putting", "driving"}))
        for point in focus:
            self.assertIn("recorded", point["goal"].lower())
            self.assertIn("9-hole or 18-hole rounds", point["goal"])
            self.assertNotIn("guarantee", point["goal"].lower())

    def test_valid_worsening_trend_is_explained_and_changes_priority(self):
        rounds = make_rounds(
            {"driving", "approach"},
            count=8,
            driving_hits_by_round=[4, 4, 4, 2, 2, 2, 2, 2],
        )
        statistics = calculate_statistics(rounds)
        recommendations = generate_recommendations(statistics)
        focus = build_next_round_focus(statistics, recommendations, rounds)
        driving = next(point for point in focus if point["category"] == "driving")
        self.assertIn("supported recent trend is also worsening", driving["why_selected"])
        self.assertTrue(any(
            item["label"] == "Recent versus previous trend"
            for item in driving["supporting_statistics"]
        ))


class NextRoundFocusIntegrationTests(unittest.TestCase):
    def test_dashboard_and_coach_share_focus_and_refresh_after_round_lifecycle(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with Database(Path(temp_dir) / "focus.db") as database:
                database.save_user_preferences("right")
                round_ids = []
                for index in range(1, 4):
                    data = make_round(index, {"putting"})
                    data.pop("id")
                    data.pop("penalties")
                    round_ids.append(database.save_round(data))

                def dashboard_focus():
                    view = build_dashboard_view(
                        database.list_rounds(),
                        club_distances=database.get_club_distances(),
                        golfer_handedness=database.get_user_preferences()[
                            "golfer_handedness"
                        ],
                    )
                    return view["next_round_focus"]

                captured = {}
                coach = SimpleNamespace(
                    content=SimpleNamespace(winfo_children=lambda: []),
                    database=database,
                    handedness_var=SimpleNamespace(set=lambda _: None),
                    _next_round_focus_section=lambda points, insufficient: captured.update(
                        points=points,
                        insufficient=insufficient,
                    ),
                    _coach_overview=lambda _: None,
                    _evaluation_card=lambda _: None,
                )

                def coach_focus():
                    captured.clear()
                    ImprovementCoachScreen.refresh(coach)
                    return captured["points"]

                initial_dashboard = dashboard_focus()
                self.assertEqual(initial_dashboard, coach_focus())
                self.assertEqual(len(initial_dashboard), 1)
                initial_baseline = initial_dashboard[0]["goal"]

                updated = make_round(1, {"putting"}, putts=39)
                updated["two_putt_holes"] = 15
                updated["three_plus_putt_holes"] = 3
                updated.pop("id")
                updated.pop("penalties")
                database.update_round(round_ids[0], updated)
                edited_dashboard = dashboard_focus()
                self.assertEqual(edited_dashboard, coach_focus())
                self.assertNotEqual(edited_dashboard[0]["goal"], initial_baseline)

                for round_id in round_ids[1:]:
                    database.delete_round(round_id)
                self.assertEqual(dashboard_focus(), [])
                self.assertEqual(coach_focus(), [])
                self.assertTrue(captured["insufficient"])

    def test_dashboard_preview_shows_goals_and_navigates_to_the_coach(self):
        widgets = []

        class FakeWidget:
            def __init__(self, _parent, **kwargs):
                self.parent = _parent
                self.kwargs = kwargs
                widgets.append(self)

            def pack(self, **_kwargs):
                self.pack_kwargs = _kwargs
                return self

        focus = [{
            "priority": 1,
            "title": "Prioritize pace on the greens",
            "goal": "Aim below your baseline of 2.33 putts/hole.",
        }]
        app = SimpleNamespace(show_screen=lambda screen_type: widgets.append(screen_type))
        screen = SimpleNamespace(
            content=object(),
            _section_heading=lambda *_: None,
            winfo_toplevel=lambda: app,
        )
        with (
            patch("screens.dashboard.ctk.CTkFrame", FakeWidget),
            patch("screens.dashboard.ctk.CTkLabel", FakeWidget),
            patch("screens.dashboard.ctk.CTkButton", FakeWidget),
            patch("screens.dashboard.font", return_value=None),
        ):
            DashboardScreen._next_round_focus_preview(screen, focus, False)

        self.assertTrue(any(
            widget.kwargs.get("text") == "Priority 1 · Prioritize pace on the greens"
            for widget in widgets
        ))
        self.assertTrue(any(
            widget.kwargs.get("text", "").startswith("Goal: ")
            for widget in widgets
        ))
        button = next(
            widget for widget in widgets
            if widget.kwargs.get("text") == "View Improvement Coach"
        )
        button.kwargs["command"]()
        self.assertIs(widgets[-1], ImprovementCoachScreen)

    def test_coach_focus_section_shows_dynamic_subtitle_and_complete_focus_point(self):
        widgets = []

        class FakeWidget:
            def __init__(self, _parent, **kwargs):
                self.parent = _parent
                self.kwargs = kwargs
                widgets.append(self)

            def pack(self, **_kwargs):
                self.pack_kwargs = _kwargs
                return self

        focus = [{
            "priority": 1,
            "title": "Prioritize pace on the greens",
            "supporting_statistics": [{
                "label": "Putts per hole",
                "value": "2.33 putts/hole",
                "sample": "54 holes",
            }],
            "why_selected": "The recorded value exceeds its threshold.",
            "strategy": "Leave a manageable second putt.",
            "goal": "Finish below your personal baseline.",
        }]
        screen = SimpleNamespace(content=object())
        with (
            patch("screens.improvement_coach.ctk.CTkFrame", FakeWidget),
            patch("screens.improvement_coach.ctk.CTkLabel", FakeWidget),
            patch("screens.improvement_coach.font", return_value=None),
        ):
            ImprovementCoachScreen._next_round_focus_section(
                screen,
                focus,
                False,
            )

        displayed_text = [
            widget.kwargs.get("text", "")
            for widget in widgets
        ]
        self.assertIn("Next Round Focus", displayed_text)
        self.assertIn(
            "One data-supported adjustment for your next round.",
            displayed_text,
        )
        self.assertTrue(any("Supporting data: Putts per hole: 2.33 putts/hole" in text
                            for text in displayed_text))
        self.assertTrue(any("Why this focus:" in text for text in displayed_text))
        self.assertTrue(any("On-course strategy:" in text for text in displayed_text))
        self.assertTrue(any("Measurable goal:" in text for text in displayed_text))


if __name__ == "__main__":
    unittest.main()
