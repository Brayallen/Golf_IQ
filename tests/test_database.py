import sqlite3
import tempfile
import unittest
from pathlib import Path

from database import Database, DatabaseError, ValidationError


def valid_round(**overrides):
    value = {"round_date": "2026-06-01", "holes_played": 18, "gross_score": 90}
    value.update(overrides)
    return value


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Database(Path(self.temp.name) / "golf.db")

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def test_round_crud_preserves_null_and_zero(self):
        record_id = self.db.save_round(valid_round(total_putts=0, fairways_hit=0, fairway_opportunities=0), {"water": 0, "out_of_bounds": 0, "lost_ball": 0, "other": 0})
        round_data = self.db.get_round(record_id)
        self.assertIsNotNone(round_data)
        self.assertEqual(round_data["total_putts"], 0)
        self.assertIsNone(round_data["greens_in_regulation"])
        self.assertEqual(round_data["penalties"]["water"], 0)
        self.assertEqual(len(self.db.list_rounds()), 1)
        self.db.update_round(record_id, valid_round(course_name="Updated", total_putts=None))
        self.assertIsNone(self.db.get_round(record_id)["total_putts"])
        self.assertEqual(self.db.get_round(record_id)["penalties"]["water"], 0)
        self.assertTrue(self.db.delete_round(record_id))
        self.assertIsNone(self.db.get_round(record_id))

    def test_rejects_invalid_rounds_before_write(self):
        with self.assertRaises(ValidationError):
            self.db.save_round(valid_round(holes_played=10))
        with self.assertRaises(ValidationError):
            self.db.save_round(valid_round(holes_played=9, gross_score=8))
        with self.assertRaises(ValidationError):
            self.db.save_round(valid_round(average_driving_distance_yd=200))
        with self.assertRaises(ValidationError):
            self.db.save_round(valid_round(average_first_putt_distance_ft=float("nan")))
        self.assertEqual(self.db.list_rounds(), [])

    def test_penalty_write_is_atomic(self):
        with self.assertRaises(ValidationError):
            self.db.save_round(valid_round(), {"water": 1})
        self.assertEqual(self.db.list_rounds(), [])

    def test_repeated_save_with_operation_id_is_idempotent(self):
        record_id = "stable-round-id"
        first = self.db.save_round(valid_round(total_putts=0), round_id=record_id)
        second = self.db.save_round(valid_round(total_putts=0), round_id=record_id)
        self.assertEqual(first, second)
        self.assertEqual(len(self.db.list_rounds()), 1)
        with self.assertRaises(DatabaseError):
            self.db.save_round(valid_round(total_putts=1), round_id=record_id)
        self.assertEqual(self.db.get_round(record_id)["total_putts"], 0)

    def test_interrupted_penalty_save_rolls_back_round(self):
        self.db.connection.execute("""
            CREATE TRIGGER interrupt_penalty_save BEFORE INSERT ON round_penalties
            WHEN NEW.category = 'other'
            BEGIN SELECT RAISE(ABORT, 'simulated interrupted penalty insert'); END
        """)
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.save_round(valid_round(), {"water": 1, "out_of_bounds": 0, "lost_ball": 0, "other": 0})
        self.assertEqual(self.db.list_rounds(), [])
        self.assertEqual(self.db.connection.execute("SELECT COUNT(*) FROM round_penalties").fetchone()[0], 0)

    def test_update_is_atomic_and_keeps_round_id(self):
        penalties = {"water": 0, "out_of_bounds": 0, "lost_ball": 0, "other": 1}
        record_id = self.db.save_round(valid_round(course_name="Before"), penalties)
        self.db.connection.execute("""
            CREATE TRIGGER interrupt_penalty_update BEFORE INSERT ON round_penalties
            WHEN NEW.category = 'other'
            BEGIN SELECT RAISE(ABORT, 'simulated interrupted update'); END
        """)
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.update_round(record_id, valid_round(course_name="After"), penalties)
        saved = self.db.get_round(record_id)
        self.assertEqual(saved["course_name"], "Before")
        self.assertEqual(saved["penalties"], penalties)
        self.db.update_round(record_id, valid_round(course_name="Edited"), clear_penalties=True)
        saved_after_edit = self.db.get_round(record_id)
        self.assertEqual(saved_after_edit["id"], record_id)
        self.assertEqual(saved_after_edit["penalties"], {})

    def test_delete_cascades_penalties_and_persistence_survives_reopen(self):
        path = Path(self.temp.name) / "persistent.db"
        self.db.close()
        database = Database(path)
        record_id = database.save_round(valid_round(total_putts=0), {"water": 1, "out_of_bounds": 0, "lost_ball": 0, "other": 0})
        database.close()
        reopened = Database(path)
        try:
            self.assertEqual(reopened.get_round(record_id)["total_putts"], 0)
            self.assertTrue(reopened.delete_round(record_id))
            self.assertEqual(reopened.connection.execute("SELECT COUNT(*) FROM round_penalties").fetchone()[0], 0)
        finally:
            reopened.close()

    def test_corrupt_database_is_reported_without_replacement(self):
        path = Path(self.temp.name) / "corrupt.db"
        original = b"not a sqlite database"
        path.write_bytes(original)
        from database import DatabaseError

        with self.assertRaisesRegex(DatabaseError, "not replaced"):
            Database(path)
        self.assertEqual(path.read_bytes(), original)

    def test_sql_constraints_and_foreign_key(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.connection.execute("INSERT INTO round_penalties VALUES ('missing', 'water', 1)")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.connection.execute("INSERT INTO rounds(id, round_date, holes_played, gross_score) VALUES ('bad', '2026-01-01', 10, 10)")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.connection.execute("INSERT INTO rounds(id, round_date, holes_played, gross_score, total_putts) VALUES ('fractional', '2026-01-01', 9, 40, 1.5)")

    def test_club_profile_update_and_backup(self):
        self.db.save_club_distance("Driver", 220.5, 250.0)
        self.db.save_club_distance("Driver", 225.0, 255.0)
        round_id = self.db.save_round(valid_round())
        self.assertEqual(self.db.get_club_distances()[0]["average_distance_yd"], 225.0)
        backup = Path(self.temp.name) / "backup.db"
        self.db.backup_to(backup)
        copy = sqlite3.connect(backup)
        try:
            result = copy.execute("SELECT average_distance_yd FROM club_distances WHERE club_name='Driver'").fetchone()
            self.assertEqual(result[0], 225.0)
            self.assertEqual(copy.execute("SELECT id FROM rounds").fetchone()[0], round_id)
        finally:
            copy.close()
        with self.assertRaises(ValidationError):
            self.db.backup_to(Path(self.temp.name) / "golf.db")

    def test_directional_counts_and_handedness_preference_persist(self):
        record_id = self.db.save_round(
            valid_round(
                fairway_opportunities=10,
                fairways_hit=6,
                fairways_missed_left=2,
                fairways_missed_right=1,
                fairways_missed_other=1,
                greens_in_regulation=15,
                greens_missed_left=1,
                greens_missed_right=1,
                greens_missed_short=1,
                greens_missed_long=0,
                greens_missed_other=0,
                ball_flight="slice",
            )
        )
        self.db.save_user_preferences("left")
        saved = self.db.get_round(record_id)
        self.assertEqual(saved["fairways_missed_right"], 1)
        self.assertEqual(saved["greens_missed_short"], 1)
        self.assertEqual(saved["ball_flight"], "slice")
        self.assertEqual(self.db.get_user_preferences()["golfer_handedness"], "left")
        self.db.save_user_preferences("right")
        self.assertEqual(self.db.get_user_preferences()["golfer_handedness"], "right")
        self.db.save_user_preferences(None)
        self.assertIsNone(self.db.get_user_preferences()["golfer_handedness"])
        with self.assertRaises(ValidationError):
            self.db.save_user_preferences("ambidextrous")

        path = Path(self.temp.name) / "reopened.db"
        self.db.save_user_preferences("left")
        self.db.backup_to(path)
        reopened = Database(path)
        try:
            reopened_record = reopened.get_round(record_id)
            self.assertEqual(reopened_record["fairways_missed_left"], 2)
            self.assertEqual(reopened_record["fairways_missed_right"], 1)
            self.assertEqual(reopened_record["ball_flight"], "slice")
            self.assertEqual(reopened.get_user_preferences()["golfer_handedness"], "left")
        finally:
            reopened.close()

    def test_directional_miss_bounds_and_complete_breakdowns_are_enforced(self):
        invalid_rounds = (
            valid_round(
                fairway_opportunities=10,
                fairways_hit=6,
                fairways_missed_left=5,
            ),
            valid_round(
                fairway_opportunities=10,
                fairways_hit=6,
                fairways_missed_left=2,
                fairways_missed_right=1,
                fairways_missed_other=0,
            ),
            valid_round(
                greens_in_regulation=15,
                greens_missed_left=1,
                greens_missed_right=1,
                greens_missed_short=1,
                greens_missed_long=1,
                greens_missed_other=0,
            ),
            valid_round(
                fairway_opportunities=10,
                fairways_hit=6,
                fairways_missed_left=1.5,
            ),
            valid_round(ball_flight="banana"),
        )
        for invalid in invalid_rounds:
            with self.subTest(invalid=invalid), self.assertRaises(ValidationError):
                self.db.save_round(invalid)
        self.assertEqual(self.db.list_rounds(), [])

        with self.assertRaises(sqlite3.IntegrityError):
            self.db.connection.execute(
                """INSERT INTO rounds(
                    id, round_date, holes_played, gross_score,
                    fairways_hit, fairway_opportunities, fairways_missed_left
                ) VALUES ('raw-invalid', '2026-06-01', 18, 90, 6, 10, 5)"""
            )

    def test_legacy_database_migration_preserves_existing_rounds(self):
        path = Path(self.temp.name) / "legacy.db"
        connection = sqlite3.connect(path)
        connection.execute("""
            CREATE TABLE rounds (
                id TEXT PRIMARY KEY, round_date TEXT NOT NULL, course_name TEXT,
                holes_played INTEGER NOT NULL, gross_score INTEGER NOT NULL,
                total_putts INTEGER, zero_putt_holes INTEGER, one_putt_holes INTEGER,
                two_putt_holes INTEGER, three_plus_putt_holes INTEGER,
                average_first_putt_distance_ft REAL, average_driving_distance_yd REAL,
                measured_drives INTEGER, longest_drive_yd REAL, fairways_hit INTEGER,
                fairway_opportunities INTEGER, driving_miss TEXT,
                greens_in_regulation INTEGER, approach_miss TEXT, chip_shots INTEGER,
                up_and_down_attempts INTEGER, up_and_down_successes INTEGER,
                bunker_visits INTEGER, sand_saves INTEGER
            )
        """)
        connection.execute("""
            CREATE TABLE round_penalties (
                round_id TEXT NOT NULL REFERENCES rounds(id) ON DELETE CASCADE,
                category TEXT NOT NULL,
                strokes INTEGER NOT NULL,
                PRIMARY KEY (round_id, category)
            )
        """)
        connection.execute("""
            CREATE TABLE club_distances (
                club_name TEXT PRIMARY KEY,
                average_distance_yd REAL,
                longest_distance_yd REAL
            )
        """)
        connection.execute(
            """INSERT INTO rounds(
                id, round_date, holes_played, gross_score, total_putts
            ) VALUES ('legacy-id', '2025-01-03', 18, 91, 0)"""
        )
        connection.execute(
            "INSERT INTO round_penalties VALUES ('legacy-id', 'water', 1)"
        )
        connection.execute(
            "INSERT INTO club_distances VALUES ('Driver', 222.5, 255.0)"
        )
        connection.commit()
        connection.close()

        migrated = Database(path)
        try:
            record = migrated.get_round("legacy-id")
            self.assertEqual(record["gross_score"], 91)
            self.assertEqual(record["total_putts"], 0)
            self.assertEqual(record["penalties"], {"water": 1})
            self.assertIsNone(record["fairways_missed_left"])
            self.assertIsNone(record["greens_missed_short"])
            self.assertIsNone(record["ball_flight"])
            driver = next(
                club for club in migrated.get_club_distances()
                if club["club_name"] == "Driver"
            )
            self.assertEqual(driver["average_distance_yd"], 222.5)
            self.assertEqual(driver["longest_distance_yd"], 255.0)
            self.assertEqual(
                migrated.connection.execute("PRAGMA user_version").fetchone()[0],
                2,
            )
            updated = dict(record)
            updated.pop("id")
            updated.pop("penalties")
            updated["fairway_opportunities"] = 10
            updated["fairways_hit"] = 6
            updated["fairways_missed_left"] = 2
            updated["fairways_missed_right"] = 1
            updated["fairways_missed_other"] = 1
            migrated.update_round("legacy-id", updated)
            updated_record = migrated.get_round("legacy-id")
            self.assertEqual(updated_record["id"], "legacy-id")
            self.assertEqual(updated_record["penalties"], {"water": 1})
            self.assertEqual(updated_record["fairways_missed_right"], 1)
            self.assertEqual(len(migrated.list_rounds()), 1)
        finally:
            migrated.close()

    def test_newer_schema_version_is_rejected_without_initializing_tables(self):
        path = Path(self.temp.name) / "future.db"
        connection = sqlite3.connect(path)
        connection.execute("PRAGMA user_version = 3")
        connection.commit()
        connection.close()

        with self.assertRaisesRegex(DatabaseError, "newer than supported"):
            Database(path)
        check = sqlite3.connect(path)
        try:
            self.assertEqual(
                check.execute("PRAGMA user_version").fetchone()[0],
                3,
            )
            self.assertEqual(
                check.execute(
                    "SELECT COUNT(*) FROM sqlite_master WHERE type='table'"
                ).fetchone()[0],
                0,
            )
        finally:
            check.close()


if __name__ == "__main__":
    unittest.main()
