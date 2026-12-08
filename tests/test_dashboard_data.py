"""Dashboard presentation checks independent of the graphical toolkit."""

import tempfile
import unittest
from pathlib import Path

from database import Database
from screens.dashboard import recent_round_summary, recent_round_summary_wraplength
from screens.dashboard_data import build_dashboard_view, format_metric, sample_text


class DashboardDataTests(unittest.TestCase):
    def test_recent_round_summary_preserves_literal_course_text_and_wraps_to_row(self):
        course_name = "North 'Course' <b>& " + ("long-name " * 700)
        summary = recent_round_summary({
            "holes_played": 18,
            "gross_score": 90,
            "course_name": course_name,
        })

        self.assertIn(course_name, summary)
        self.assertEqual(
            recent_round_summary_wraplength(640),
            640 - 116,
        )
        self.assertEqual(recent_round_summary_wraplength(100), 1)

    def test_empty_state_and_unavailable_format(self):
        view = build_dashboard_view([])
        self.assertTrue(view["is_empty"])
        self.assertEqual(view["round_count"], 0)
        self.assertEqual(view["recent_rounds"], [])
        self.assertEqual(view["score_history"], [])
        self.assertFalse(view["recommendations"]["has_recommendations"])
        self.assertTrue(
            all(
                item["message"] == "Not enough data yet"
                for item in view["recommendations"]["evaluations"].values()
            )
        )
        self.assertEqual(format_metric({"value": None, "unit": "yd"}), "N/A")

    def test_formatting_units_precision_counts_and_sample_labels(self):
        self.assertEqual(format_metric({"value": 233.333, "unit": "yd"}), "233.3 yd")
        self.assertEqual(format_metric({"value": 66.666, "unit": "%"}), "66.7%")
        self.assertEqual(format_metric({"value": 2.0, "unit": "strokes/hole"}), "2.0 strokes/hole")
        self.assertEqual(format_metric({"value": 12, "unit": "successes"}, count=True), "12 successes")
        self.assertEqual(
            sample_text({"sample_size": 14, "sample_unit": "eligible fairway opportunities"}),
            "Sample: 14 eligible fairway opportunities",
        )

    def test_database_values_match_independent_dashboard_calculations(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with Database(Path(temp_dir) / "dashboard.db") as db:
                db.save_round(
                    {"round_date": "2026-11-01", "course_name": "Pine Ridge", "holes_played": 9,
                     "gross_score": 45, "total_putts": 18},
                    {"water": 0, "out_of_bounds": 0, "lost_ball": 0, "other": 0},
                )
                db.save_round(
                    {"round_date": "2026-11-02", "holes_played": 18, "gross_score": 90,
                     "total_putts": 36, "fairways_hit": 7, "fairway_opportunities": 14,
                     "greens_in_regulation": 12, "average_driving_distance_yd": 200,
                     "measured_drives": 2, "three_plus_putt_holes": 3,
                     "zero_putt_holes": 0, "one_putt_holes": 3,
                     "two_putt_holes": 12, "up_and_down_successes": 4,
                     "up_and_down_attempts": 10, "sand_saves": 3, "bunker_visits": 5},
                    {"water": 2, "out_of_bounds": 0, "lost_ball": 0, "other": 0},
                )
                view = build_dashboard_view(db.list_rounds())
                metrics = view["metrics"]
                self.assertFalse(view["is_empty"])
                self.assertEqual(metrics["score_9_hole"]["value"], 45)
                self.assertEqual(metrics["score_18_hole"]["value"], 90)
                self.assertEqual(metrics["score_18_hole_equivalent"]["value"], 90)
                self.assertEqual(metrics["putts_per_hole"]["value"], 2)
                self.assertEqual(metrics["fairway_accuracy_pct"]["value"], 50)
                self.assertAlmostEqual(metrics["gir_pct"]["value"], 100 * 12 / 18)
                self.assertEqual(metrics["driving_average_yd"]["value"], 200)
                self.assertEqual(metrics["penalties_per_9_hole_round"]["value"], 0)
                self.assertEqual(metrics["penalties_per_18_hole_round"]["value"], 2)
                self.assertEqual(len(view["recent_rounds"]), 2)
                self.assertIn("Pine Ridge", view["recent_rounds"][1]["course_name"])
                self.assertEqual([item["value"] for item in view["score_history"]], [5, 5])

    def test_view_refresh_reflects_round_save_edit_and_delete(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with Database(Path(temp_dir) / "refresh.db") as db:
                round_data = {"round_date": "2026-12-01", "holes_played": 9, "gross_score": 45}
                round_id = db.save_round(round_data)
                self.assertEqual(build_dashboard_view(db.list_rounds())["metrics"]["score_9_hole"]["value"], 45)
                updated = {**round_data, "gross_score": 50}
                db.update_round(round_id, updated)
                self.assertEqual(build_dashboard_view(db.list_rounds())["metrics"]["score_9_hole"]["value"], 50)
                self.assertTrue(db.delete_round(round_id))
                self.assertTrue(build_dashboard_view(db.list_rounds())["is_empty"])


if __name__ == "__main__":
    unittest.main()
