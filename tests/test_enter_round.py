import tempfile
import unittest
from pathlib import Path

from database import Database, ValidationError
from screens.enter_round import parse_round_form


def base_form(**values):
    form = {"round_date": "06/01/26", "course_name": "", "holes_played": "18", "gross_score": "90"}
    form.update(values)
    return form


class EnterRoundValidationTests(unittest.TestCase):
    def test_required_only_round_keeps_optional_values_missing(self):
        data, penalties = parse_round_form(base_form())
        self.assertIsNone(data["total_putts"])
        self.assertIsNone(data["average_driving_distance_yd"])
        self.assertIsNone(data["greens_in_regulation"])
        self.assertIsNone(penalties)

    def test_entered_dates_normalize_to_iso_and_preserve_existing_storage(self):
        for entered, expected in (
            ("12/12/26", "2026-12-12"),
            ("11/07/26", "2026-11-07"),
        ):
            with self.subTest(entered=entered):
                data, _ = parse_round_form(base_form(round_date=entered))
                self.assertEqual(data["round_date"], expected)
                with tempfile.TemporaryDirectory() as directory:
                    with Database(Path(directory) / "date.db") as database:
                        round_id = database.save_round(data)
                        self.assertEqual(database.get_round(round_id)["round_date"], expected)

    def test_complete_round_and_recorded_zeroes(self):
        form = base_form(
            total_putts="0", average_first_putt_distance_ft="0.5",
            average_driving_distance_yd="200.25", measured_drives="1", longest_drive_yd="200.25",
            fairways_hit="0", fairway_opportunities="0", greens_in_regulation="0",
            chip_shots="0", up_and_down_attempts="0", up_and_down_successes="0",
            bunker_visits="0", sand_saves="0", penalty_water="0",
            penalty_out_of_bounds="0", penalty_lost_ball="0", penalty_other="0",
        )
        data, penalties = parse_round_form(form)
        self.assertEqual(data["total_putts"], 0)
        self.assertEqual(data["average_driving_distance_yd"], 200.25)
        self.assertEqual(penalties, {"water": 0, "out_of_bounds": 0, "lost_ball": 0, "other": 0})

    def test_directional_miss_breakdowns_and_ball_flight_parse(self):
        complete = base_form(
            fairway_opportunities="10",
            fairways_hit="6",
            fairways_missed_left="2",
            fairways_missed_right="1",
            fairways_missed_other="1",
            greens_in_regulation="15",
            greens_missed_left="1",
            greens_missed_right="0",
            greens_missed_short="1",
            greens_missed_long="1",
            greens_missed_other="0",
            ball_flight="draw",
        )
        data, _ = parse_round_form(complete)
        self.assertEqual(data["fairways_missed_left"], 2)
        self.assertEqual(data["greens_missed_long"], 1)
        self.assertEqual(data["ball_flight"], "draw")

        partial = base_form(
            fairway_opportunities="10",
            fairways_hit="6",
            fairways_missed_left="2",
        )
        partial_data, _ = parse_round_form(partial)
        self.assertEqual(partial_data["fairways_missed_right"], None)

    def test_directional_miss_validation_rejects_bad_counts_and_flight(self):
        invalid_forms = (
            base_form(fairways_missed_left="1"),
            base_form(
                fairway_opportunities="10",
                fairways_hit="6",
                fairways_missed_left="5",
            ),
            base_form(
                fairway_opportunities="10",
                fairways_hit="6",
                fairways_missed_left="2",
                fairways_missed_right="1",
                fairways_missed_other="0",
            ),
            base_form(
                greens_in_regulation="15",
                greens_missed_left="1",
                greens_missed_right="1",
                greens_missed_short="1",
                greens_missed_long="1",
                greens_missed_other="0",
            ),
            base_form(
                fairway_opportunities="10",
                fairways_hit="6",
                fairways_missed_right="1.5",
            ),
            base_form(ball_flight="banana"),
        )
        for form in invalid_forms:
            with self.subTest(form=form), self.assertRaises(ValidationError):
                parse_round_form(form)

    def test_all_supported_ball_flight_values_parse(self):
        for ball_flight in (
            "straight",
            "push",
            "pull",
            "slice",
            "hook",
            "fade",
            "draw",
        ):
            with self.subTest(ball_flight=ball_flight):
                data, _ = parse_round_form(base_form(ball_flight=ball_flight))
                self.assertEqual(data["ball_flight"], ball_flight)

    def test_nine_hole_putting_distribution_and_optional_misses(self):
        form = base_form(holes_played="9", gross_score="45", zero_putt_holes="0", one_putt_holes="2", two_putt_holes="6", three_plus_putt_holes="1", total_putts="18", driving_miss="left", approach_miss="long")
        data, _ = parse_round_form(form)
        self.assertEqual(data["holes_played"], 9)
        self.assertEqual(data["driving_miss"], "left")
        self.assertEqual(data["approach_miss"], "long")

    def test_invalid_forms_are_rejected(self):
        invalid_forms = [
            base_form(round_date="2026-02-30"),
            base_form(round_date="02/29/01"),
            base_form(round_date="11/31/26"),
            base_form(round_date="11/07/2026"),
            base_form(round_date="2026-11-07"),
            base_form(round_date="1/2/26"),
            base_form(holes_played=""),
            base_form(gross_score=""),
            base_form(holes_played="9", gross_score="8"),
            base_form(total_putts="91"),
            base_form(total_putts="1.5"),
            base_form(total_putts="-1"),
            base_form(average_first_putt_distance_ft="NaN"),
            base_form(average_first_putt_distance_ft="Infinity"),
            base_form(average_driving_distance_yd="200"),
            base_form(measured_drives="2"),
            base_form(average_driving_distance_yd="200", measured_drives="2", longest_drive_yd="199"),
            base_form(fairways_hit="8", fairway_opportunities="7"),
            base_form(fairway_opportunities="19", fairways_hit="0"),
            base_form(greens_in_regulation="19"),
            base_form(up_and_down_attempts="2", up_and_down_successes="3"),
            base_form(bunker_visits="2", sand_saves="3"),
            base_form(zero_putt_holes="0", one_putt_holes="18", two_putt_holes="0", three_plus_putt_holes="0", total_putts="17"),
            base_form(zero_putt_holes="0"),
            base_form(penalty_water="1"),
            base_form(penalty_water="one", penalty_out_of_bounds="0", penalty_lost_ball="0", penalty_other="0"),
        ]
        for form in invalid_forms:
            with self.subTest(form=form), self.assertRaises(ValidationError):
                parse_round_form(form)

    def test_parsed_form_saves_through_database_api(self):
        form = base_form(total_putts="0")
        data, penalties = parse_round_form(form)
        with tempfile.TemporaryDirectory() as directory:
            with Database(Path(directory) / "rounds.db") as database:
                record_id = database.save_round(data, penalties)
                saved = database.get_round(record_id)
                self.assertEqual(saved["total_putts"], 0)
                self.assertIsNone(saved["greens_in_regulation"])
                self.assertEqual(len(database.list_rounds()), 1)


if __name__ == "__main__":
    unittest.main()
