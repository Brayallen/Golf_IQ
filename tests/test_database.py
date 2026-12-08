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


if __name__ == "__main__":
    unittest.main()
