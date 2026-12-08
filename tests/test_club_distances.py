import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from app import GolfIQApp
from database import CLUB_NAMES, Database, ValidationError
from screens.club_distances import (
    format_yards,
    parse_club_distances,
    save_club_profile,
)


def empty_form(**overrides):
    values = {club_name: ("", "") for club_name in CLUB_NAMES}
    values.update(overrides)
    return values


class ClubDistanceFormTests(unittest.TestCase):
    def test_blanks_remain_unavailable_and_zero_is_recorded(self):
        profile = parse_club_distances(
            empty_form(
                **{
                    "Driver": ("0", "0"),
                    "3-wood": ("220.25", ""),
                    "5-wood": ("", "199.75"),
                }
            )
        )

        self.assertEqual(profile["Driver"], (0.0, 0.0))
        self.assertEqual(profile["3-wood"], (220.25, None))
        self.assertEqual(profile["5-wood"], (None, 199.75))

    def test_rejects_non_numeric_negative_and_non_finite_distances(self):
        invalid_values = ("abc", "-1", "NaN", "Infinity", "-Infinity", "1e309")
        for invalid in invalid_values:
            with self.subTest(value=invalid), self.assertRaises(ValidationError):
                parse_club_distances(empty_form(**{"Driver": (invalid, "")}))

    def test_longest_distance_must_not_be_shorter_than_average(self):
        with self.assertRaisesRegex(ValidationError, "cannot be shorter"):
            parse_club_distances(empty_form(**{"Driver": ("220.1", "220")}))

        self.assertEqual(
            parse_club_distances(empty_form(**{"Driver": ("220.1", "220.1")}))[
                "Driver"
            ],
            (220.1, 220.1),
        )

    def test_requires_exact_supported_club_set(self):
        values = empty_form()
        del values["Driver"]
        with self.assertRaisesRegex(ValidationError, "every supported club"):
            parse_club_distances(values)

    def test_display_labels_yards_and_missing_values(self):
        self.assertEqual(format_yards(0), "0.0 yd")
        self.assertEqual(format_yards(215.26), "215.3 yd")
        self.assertEqual(format_yards(None), "N/A")


class ClubDistancePersistenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp.name) / "golf.db"
        self.database = Database(self.database_path)

    def tearDown(self):
        self.database.close()
        self.temp.cleanup()

    def test_save_update_clear_and_reopen_profile(self):
        save_club_profile(
            self.database,
            parse_club_distances(
                empty_form(**{"Driver": ("220.25", "250.5"), "7-iron": ("0", "0")})
            ),
        )
        self.database.close()

        reopened = Database(self.database_path)
        try:
            profile = {row["club_name"]: row for row in reopened.get_club_distances()}
            self.assertEqual(profile["Driver"]["average_distance_yd"], 220.25)
            self.assertEqual(profile["Driver"]["longest_distance_yd"], 250.5)
            self.assertEqual(profile["7-iron"]["average_distance_yd"], 0)
            self.assertEqual(profile["7-iron"]["longest_distance_yd"], 0)
            self.assertIsNone(profile["3-iron"]["average_distance_yd"])

            updated = parse_club_distances(
                empty_form(**{"Driver": ("230.5", ""), "7-iron": ("", "")})
            )
            save_club_profile(reopened, updated)
            profile = {row["club_name"]: row for row in reopened.get_club_distances()}
            self.assertEqual(profile["Driver"]["average_distance_yd"], 230.5)
            self.assertIsNone(profile["Driver"]["longest_distance_yd"])
            self.assertIsNone(profile["7-iron"]["average_distance_yd"])
            self.assertIsNone(profile["7-iron"]["longest_distance_yd"])
            self.assertEqual(
                reopened.connection.execute(
                    "SELECT COUNT(*) FROM club_distances"
                ).fetchone()[0],
                1,
            )
        finally:
            reopened.close()

    def test_failed_profile_save_rolls_back_all_clubs(self):
        self.database.connection.execute("""
            CREATE TRIGGER interrupt_club_profile
            BEFORE INSERT ON club_distances
            WHEN NEW.club_name = '5-wood'
            BEGIN SELECT RAISE(ABORT, 'simulated interrupted profile save'); END
        """)
        profile = parse_club_distances(
            empty_form(
                **{
                    "Driver": ("220", "240"),
                    "3-wood": ("200", "220"),
                    "5-wood": ("180", "200"),
                }
            )
        )

        with self.assertRaises(sqlite3.IntegrityError):
            save_club_profile(self.database, profile)

        self.assertTrue(
            all(
                club["average_distance_yd"] is None
                and club["longest_distance_yd"] is None
                for club in self.database.get_club_distances()
            )
        )


class ClubDistanceNavigationTests(unittest.TestCase):
    def test_navigation_passes_the_shared_database_to_the_screen(self):
        created = {}

        class FakeClubDistancesScreen:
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
            patch("app.ClubDistancesScreen", FakeClubDistancesScreen),
            patch.dict(
                GolfIQApp.SCREENS,
                {"Club Distances": FakeClubDistancesScreen},
            ),
        ):
            GolfIQApp.show_screen(
                app_stub,
                GolfIQApp.SCREENS["Club Distances"],
            )

        self.assertIs(created["master"], content)
        self.assertIs(created["database"], shared_database)
        self.assertEqual(created["pack_options"], {"fill": "both", "expand": True})


if __name__ == "__main__":
    unittest.main()
