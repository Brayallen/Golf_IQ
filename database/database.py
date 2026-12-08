"""Validated, transactional SQLite storage for GolfIQ rounds and clubs."""

from __future__ import annotations

from contextlib import contextmanager
from datetime import date
import math
import os
from pathlib import Path
import sqlite3
import tempfile
from typing import Any, Iterator, Mapping
from uuid import uuid4


PENALTY_CATEGORIES = ("water", "out_of_bounds", "lost_ball", "other")
CLUB_NAMES = (
    "Driver", "3-wood", "5-wood", "3-iron", "4-iron", "5-iron", "6-iron",
    "7-iron", "8-iron", "9-iron", "Pitching wedge", "Sand wedge", "Lob wedge",
)
ROUND_FIELDS = (
    "round_date", "course_name", "holes_played", "gross_score", "total_putts",
    "zero_putt_holes", "one_putt_holes", "two_putt_holes", "three_plus_putt_holes",
    "average_first_putt_distance_ft", "average_driving_distance_yd", "measured_drives",
    "longest_drive_yd", "fairways_hit", "fairway_opportunities", "driving_miss",
    "fairways_missed_left", "fairways_missed_right", "fairways_missed_other",
    "greens_in_regulation", "approach_miss", "greens_missed_left",
    "greens_missed_right", "greens_missed_short", "greens_missed_long",
    "greens_missed_other", "ball_flight", "chip_shots", "up_and_down_attempts",
    "up_and_down_successes", "bunker_visits", "sand_saves",
)
COUNT_FIELDS = {
    "total_putts", "zero_putt_holes", "one_putt_holes", "two_putt_holes",
    "three_plus_putt_holes", "measured_drives", "fairways_hit", "fairway_opportunities",
    "greens_in_regulation", "chip_shots", "up_and_down_attempts", "up_and_down_successes",
    "bunker_visits", "sand_saves", "fairways_missed_left", "fairways_missed_right",
    "fairways_missed_other", "greens_missed_left", "greens_missed_right",
    "greens_missed_short", "greens_missed_long", "greens_missed_other",
}
DISTANCE_FIELDS = {
    "average_first_putt_distance_ft", "average_driving_distance_yd", "longest_drive_yd",
}
NONNEGATIVE_FIELDS = COUNT_FIELDS | DISTANCE_FIELDS
ENUMS = {
    "driving_miss": {"left", "right", "short"},
    "approach_miss": {"left", "right", "short", "long"},
    "ball_flight": {"straight", "push", "pull", "slice", "hook", "fade", "draw"},
}
HANDEDNESS_OPTIONS = {"right", "left"}
FAIRWAY_MISS_FIELDS = (
    "fairways_missed_left",
    "fairways_missed_right",
    "fairways_missed_other",
)
GREEN_MISS_FIELDS = (
    "greens_missed_left",
    "greens_missed_right",
    "greens_missed_short",
    "greens_missed_long",
    "greens_missed_other",
)


class DatabaseError(Exception):
    """Base exception for persistence errors."""


class ValidationError(DatabaseError, ValueError):
    """Raised when a record violates the GolfIQ input rules."""


def _validate_round(data: Mapping[str, Any]) -> dict[str, Any]:
    unknown = set(data) - set(ROUND_FIELDS)
    if unknown:
        raise ValidationError(f"Unknown round fields: {', '.join(sorted(unknown))}")
    clean = {field: data.get(field) for field in ROUND_FIELDS}
    if not clean["round_date"]:
        raise ValidationError("round_date is required")
    try:
        date.fromisoformat(str(clean["round_date"]))
    except ValueError as exc:
        raise ValidationError("round_date must be an ISO date (YYYY-MM-DD)") from exc
    clean["round_date"] = str(clean["round_date"])
    if clean["holes_played"] not in (9, 18):
        raise ValidationError("holes_played must be 9 or 18")
    if isinstance(clean["gross_score"], bool) or not isinstance(clean["gross_score"], int):
        raise ValidationError("gross_score must be a whole number")
    if clean["gross_score"] < clean["holes_played"]:
        raise ValidationError("gross_score cannot be less than holes_played")
    holes, score = clean["holes_played"], clean["gross_score"]
    for field in NONNEGATIVE_FIELDS:
        value = clean[field]
        if value is None:
            continue
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValidationError(f"{field} must be a nonnegative number")
        if not math.isfinite(value) or value < 0:
            raise ValidationError(f"{field} must be a finite nonnegative number")
        if field in COUNT_FIELDS and not isinstance(value, int):
            raise ValidationError(f"{field} must be a whole number")
    if clean["total_putts"] is not None and clean["total_putts"] > score:
        raise ValidationError("total_putts cannot exceed gross_score")
    distribution = [clean[k] for k in ("zero_putt_holes", "one_putt_holes", "two_putt_holes", "three_plus_putt_holes")]
    if any(v is not None for v in distribution):
        if any(v is None for v in distribution) or sum(distribution) != holes:
            raise ValidationError("Putting distribution counts must all be provided and sum to holes_played")
        minimum_putts = distribution[1] + 2 * distribution[2] + 3 * distribution[3]
        if clean["total_putts"] is not None and clean["total_putts"] < minimum_putts:
            raise ValidationError("total_putts is below the minimum implied by the putting distribution")
    pairs = (("average_driving_distance_yd", "measured_drives"), ("fairways_hit", "fairway_opportunities"), ("up_and_down_successes", "up_and_down_attempts"), ("sand_saves", "bunker_visits"))
    for left, right in pairs:
        if (clean[left] is None) != (clean[right] is None):
            raise ValidationError(f"{left} and {right} must be entered together")
    if clean["longest_drive_yd"] is not None and clean["average_driving_distance_yd"] is not None and clean["longest_drive_yd"] < clean["average_driving_distance_yd"]:
        raise ValidationError("longest_drive_yd cannot be shorter than average_driving_distance_yd")
    for count, limit in (("fairways_hit", "fairway_opportunities"), ("greens_in_regulation", "holes_played"), ("up_and_down_successes", "up_and_down_attempts"), ("sand_saves", "bunker_visits")):
        if clean[count] is not None and clean[count] > clean[limit]:
            raise ValidationError(f"{count} cannot exceed {limit}")
    if clean["fairway_opportunities"] is not None and clean["fairway_opportunities"] > holes:
        raise ValidationError("fairway_opportunities cannot exceed holes_played")
    fairway_miss_counts = [clean[field] for field in FAIRWAY_MISS_FIELDS]
    if any(value is not None for value in fairway_miss_counts):
        if clean["fairway_opportunities"] is None or clean["fairways_hit"] is None:
            raise ValidationError(
                "Record fairway opportunities and fairways hit before entering directional misses"
            )
        fairways_missed = clean["fairway_opportunities"] - clean["fairways_hit"]
        recorded_fairway_misses = sum(value or 0 for value in fairway_miss_counts)
        if recorded_fairway_misses > fairways_missed:
            raise ValidationError("Directional fairway misses cannot exceed missed fairways")
        if all(value is not None for value in fairway_miss_counts) and recorded_fairway_misses != fairways_missed:
            raise ValidationError("A complete fairway miss breakdown must equal missed fairways")
    green_miss_counts = [clean[field] for field in GREEN_MISS_FIELDS]
    if any(value is not None for value in green_miss_counts):
        if clean["greens_in_regulation"] is None:
            raise ValidationError(
                "Record greens in regulation before entering directional green misses"
            )
        greens_missed = holes - clean["greens_in_regulation"]
        recorded_green_misses = sum(value or 0 for value in green_miss_counts)
        if recorded_green_misses > greens_missed:
            raise ValidationError("Directional green misses cannot exceed missed greens")
        if all(value is not None for value in green_miss_counts) and recorded_green_misses != greens_missed:
            raise ValidationError("A complete green miss breakdown must equal missed greens")
    for field, allowed in ENUMS.items():
        if clean[field] is not None and clean[field] not in allowed:
            raise ValidationError(f"{field} must be one of: {', '.join(sorted(allowed))}")
    if clean["course_name"] is not None:
        clean["course_name"] = str(clean["course_name"])
    return clean


class Database:
    """One connection manager. Create it with the SQLite file path to use."""

    SCHEMA_VERSION = 2

    def __init__(self, path: str | Path = "golf_data.db") -> None:
        self.path = str(path)
        self.connection: sqlite3.Connection | None = None
        try:
            if self.path != ":memory:":
                Path(self.path).parent.mkdir(parents=True, exist_ok=True)
            self.connection = sqlite3.connect(self.path, isolation_level=None)
            self.connection.row_factory = sqlite3.Row
            self.connection.execute("PRAGMA foreign_keys = ON")
            self.initialize()
        except (sqlite3.DatabaseError, OSError) as exc:
            if self.connection is not None:
                self.connection.close()
            raise DatabaseError(
                f"Database unavailable or corrupted at {self.path!r}. Existing data was not replaced. "
                "Restore a known-good backup or move the damaged file aside before restarting."
            ) from exc
        except Exception:
            if self.connection is not None:
                self.connection.close()
            raise

    def close(self) -> None:
        if self.connection is not None:
            self.connection.close()

    def __enter__(self) -> "Database":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        if self.connection is None:
            raise DatabaseError("Database connection is closed")
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            yield self.connection
        except Exception:
            self.connection.rollback()
            raise
        else:
            self.connection.commit()

    def initialize(self) -> None:
        schema_version = self.connection.execute("PRAGMA user_version").fetchone()[0]
        if schema_version > self.SCHEMA_VERSION:
            raise DatabaseError(
                f"Database schema version {schema_version} is newer than supported "
                f"version {self.SCHEMA_VERSION}; existing data was not modified."
            )
        numeric_checks = ",\n".join(
            f"CHECK ({field} IS NULL OR ({field} >= 0 AND "
            f"typeof({field}) = '{'integer' if field in COUNT_FIELDS else 'real'}'))"
            for field in sorted(NONNEGATIVE_FIELDS)
        )
        schema_script = f"""
            CREATE TABLE IF NOT EXISTS rounds (
                id TEXT PRIMARY KEY,
                round_date TEXT NOT NULL,
                course_name TEXT,
                holes_played INTEGER NOT NULL CHECK (holes_played IN (9, 18)),
                gross_score INTEGER NOT NULL CHECK (typeof(gross_score) = 'integer' AND gross_score >= holes_played),
                total_putts INTEGER CHECK (total_putts IS NULL OR (total_putts >= 0 AND total_putts <= gross_score)),
                zero_putt_holes INTEGER, one_putt_holes INTEGER, two_putt_holes INTEGER,
                three_plus_putt_holes INTEGER,
                average_first_putt_distance_ft REAL,
                average_driving_distance_yd REAL, measured_drives INTEGER,
                longest_drive_yd REAL, fairways_hit INTEGER, fairway_opportunities INTEGER,
                driving_miss TEXT CHECK (driving_miss IS NULL OR driving_miss IN ('left','right','short')),
                fairways_missed_left INTEGER, fairways_missed_right INTEGER,
                fairways_missed_other INTEGER,
                greens_in_regulation INTEGER, approach_miss TEXT CHECK (approach_miss IS NULL OR approach_miss IN ('left','right','short','long')),
                greens_missed_left INTEGER, greens_missed_right INTEGER,
                greens_missed_short INTEGER, greens_missed_long INTEGER,
                greens_missed_other INTEGER,
                ball_flight TEXT CHECK (ball_flight IS NULL OR ball_flight IN ('straight','push','pull','slice','hook','fade','draw')),
                chip_shots INTEGER, up_and_down_attempts INTEGER, up_and_down_successes INTEGER,
                bunker_visits INTEGER, sand_saves INTEGER,
                CHECK ((average_driving_distance_yd IS NULL) = (measured_drives IS NULL)),
                CHECK ((fairways_hit IS NULL) = (fairway_opportunities IS NULL)),
                CHECK ((up_and_down_successes IS NULL) = (up_and_down_attempts IS NULL)),
                CHECK ((sand_saves IS NULL) = (bunker_visits IS NULL)),
                CHECK (fairway_opportunities IS NULL OR fairway_opportunities <= holes_played),
                CHECK (fairways_hit IS NULL OR fairways_hit <= fairway_opportunities),
                CHECK (greens_in_regulation IS NULL OR greens_in_regulation <= holes_played),
                CHECK (up_and_down_successes IS NULL OR up_and_down_successes <= up_and_down_attempts),
                CHECK (sand_saves IS NULL OR sand_saves <= bunker_visits),
                CHECK (longest_drive_yd IS NULL OR average_driving_distance_yd IS NULL OR longest_drive_yd >= average_driving_distance_yd),
                CHECK ((zero_putt_holes IS NULL AND one_putt_holes IS NULL AND two_putt_holes IS NULL AND three_plus_putt_holes IS NULL)
                    OR (zero_putt_holes IS NOT NULL AND one_putt_holes IS NOT NULL AND two_putt_holes IS NOT NULL AND three_plus_putt_holes IS NOT NULL
                        AND zero_putt_holes + one_putt_holes + two_putt_holes + three_plus_putt_holes = holes_played)),
                {numeric_checks}
            );
            CREATE TABLE IF NOT EXISTS round_penalties (
                round_id TEXT NOT NULL REFERENCES rounds(id) ON DELETE CASCADE,
                category TEXT NOT NULL CHECK (category IN ('water','out_of_bounds','lost_ball','other')),
                strokes INTEGER NOT NULL CHECK (typeof(strokes) = 'integer' AND strokes >= 0),
                PRIMARY KEY (round_id, category)
            );
            CREATE TABLE IF NOT EXISTS club_distances (
                club_name TEXT PRIMARY KEY,
                average_distance_yd REAL CHECK (average_distance_yd IS NULL OR average_distance_yd >= 0),
                longest_distance_yd REAL CHECK (longest_distance_yd IS NULL OR longest_distance_yd >= 0),
                CHECK (average_distance_yd IS NOT NULL OR longest_distance_yd IS NOT NULL),
                CHECK (longest_distance_yd IS NULL OR average_distance_yd IS NULL OR longest_distance_yd >= average_distance_yd)
            );
            CREATE INDEX IF NOT EXISTS idx_rounds_date_id ON rounds(round_date, id);
        """
        try:
            self.connection.executescript("BEGIN IMMEDIATE;\n" + schema_script + "\nCOMMIT;")
            self._migrate_schema()
        except Exception:
            if self.connection.in_transaction:
                self.connection.rollback()
            raise

    def _migrate_schema(self) -> None:
        added_columns = {
            "fairways_missed_left": "INTEGER",
            "fairways_missed_right": "INTEGER",
            "fairways_missed_other": "INTEGER",
            "greens_missed_left": "INTEGER",
            "greens_missed_right": "INTEGER",
            "greens_missed_short": "INTEGER",
            "greens_missed_long": "INTEGER",
            "greens_missed_other": "INTEGER",
            "ball_flight": "TEXT CHECK (ball_flight IS NULL OR ball_flight IN ('straight','push','pull','slice','hook','fade','draw'))",
        }
        with self.transaction() as conn:
            schema_version = conn.execute("PRAGMA user_version").fetchone()[0]
            if schema_version > self.SCHEMA_VERSION:
                raise DatabaseError(
                    f"Database schema version {schema_version} is newer than supported "
                    f"version {self.SCHEMA_VERSION}."
                )
            existing_columns = {
                row["name"] for row in conn.execute("PRAGMA table_info(rounds)")
            }
            for field, column_type in added_columns.items():
                if field in existing_columns:
                    continue
                if field in COUNT_FIELDS:
                    column_type += (
                        f" CHECK ({field} IS NULL OR "
                        f"(typeof({field}) = 'integer' AND {field} >= 0))"
                    )
                conn.execute(f"ALTER TABLE rounds ADD COLUMN {field} {column_type}")

            conn.execute("""
                CREATE TABLE IF NOT EXISTS user_preferences (
                    preference_id INTEGER PRIMARY KEY CHECK (preference_id = 1),
                    golfer_handedness TEXT CHECK (
                        golfer_handedness IS NULL OR golfer_handedness IN ('right', 'left')
                    )
                )
            """)
            fairway_any = " OR ".join(f"NEW.{field} IS NOT NULL" for field in FAIRWAY_MISS_FIELDS)
            fairway_all = " AND ".join(f"NEW.{field} IS NOT NULL" for field in FAIRWAY_MISS_FIELDS)
            fairway_sum = " + ".join(f"COALESCE(NEW.{field}, 0)" for field in FAIRWAY_MISS_FIELDS)
            green_any = " OR ".join(f"NEW.{field} IS NOT NULL" for field in GREEN_MISS_FIELDS)
            green_all = " AND ".join(f"NEW.{field} IS NOT NULL" for field in GREEN_MISS_FIELDS)
            green_sum = " + ".join(f"COALESCE(NEW.{field}, 0)" for field in GREEN_MISS_FIELDS)
            directional_invalid = f"""
                (({fairway_any}) AND (
                    NEW.fairway_opportunities IS NULL OR NEW.fairways_hit IS NULL OR
                    ({fairway_sum}) > NEW.fairway_opportunities - NEW.fairways_hit OR
                    (({fairway_all}) AND
                     ({fairway_sum}) != NEW.fairway_opportunities - NEW.fairways_hit)
                )) OR
                (({green_any}) AND (
                    NEW.greens_in_regulation IS NULL OR
                    ({green_sum}) > NEW.holes_played - NEW.greens_in_regulation OR
                    (({green_all}) AND
                     ({green_sum}) != NEW.holes_played - NEW.greens_in_regulation)
                ))
            """
            for event in ("INSERT", "UPDATE"):
                conn.execute(f"""
                    CREATE TRIGGER IF NOT EXISTS validate_directional_misses_{event.lower()}
                    BEFORE {event} ON rounds
                    WHEN {directional_invalid}
                    BEGIN
                        SELECT RAISE(ABORT, 'directional miss counts do not match missed opportunities');
                    END
                """)
            conn.execute(f"PRAGMA user_version = {self.SCHEMA_VERSION}")

    @staticmethod
    def _round_record(row: sqlite3.Row, penalties: dict[str, int] | None = None) -> dict[str, Any]:
        result = dict(row)
        result["penalties"] = penalties if penalties is not None else {}
        return result

    def _get_penalties(self, round_id: str) -> dict[str, int]:
        rows = self.connection.execute("SELECT category, strokes FROM round_penalties WHERE round_id = ? ORDER BY category", (round_id,))
        return {row["category"]: row["strokes"] for row in rows}

    def save_round(self, data: Mapping[str, Any], penalties: Mapping[str, int] | None = None, round_id: str | None = None) -> str:
        clean = _validate_round(data)
        penalty_values = self._validate_penalties(penalties)
        record_id = round_id or str(uuid4())
        fields = ("id", *ROUND_FIELDS)
        with self.transaction() as conn:
            existing = conn.execute("SELECT * FROM rounds WHERE id = ?", (record_id,)).fetchone()
            if existing is not None:
                existing_values = {field: existing[field] for field in ROUND_FIELDS}
                if existing_values == clean and self._get_penalties(record_id) == (penalty_values or {}):
                    return record_id
                raise DatabaseError(f"Round ID already exists with different data: {record_id}")
            conn.execute(f"INSERT INTO rounds ({', '.join(fields)}) VALUES ({', '.join('?' for _ in fields)})", (record_id, *(clean[f] for f in ROUND_FIELDS)))
            if penalty_values is not None:
                conn.executemany("INSERT INTO round_penalties(round_id, category, strokes) VALUES (?, ?, ?)", ((record_id, k, v) for k, v in penalty_values.items()))
        return record_id

    @staticmethod
    def _validate_penalties(penalties: Mapping[str, int] | None) -> dict[str, int] | None:
        if penalties is None:
            return None
        if set(penalties) != set(PENALTY_CATEGORIES):
            raise ValidationError("When recording penalties, provide all four categories")
        clean: dict[str, int] = {}
        for key in PENALTY_CATEGORIES:
            value = penalties[key]
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValidationError(f"Penalty {key} must be a nonnegative whole number")
            clean[key] = value
        return clean

    def get_round(self, round_id: str) -> dict[str, Any] | None:
        row = self.connection.execute("SELECT * FROM rounds WHERE id = ?", (round_id,)).fetchone()
        return self._round_record(row, self._get_penalties(round_id)) if row else None

    def list_rounds(self) -> list[dict[str, Any]]:
        rows = self.connection.execute("SELECT * FROM rounds ORDER BY round_date DESC, id")
        return [self._round_record(row, self._get_penalties(row["id"])) for row in rows]

    def update_round(
        self,
        round_id: str,
        data: Mapping[str, Any],
        penalties: Mapping[str, int] | None = None,
        *,
        clear_penalties: bool = False,
    ) -> None:
        clean = _validate_round(data)
        penalty_values = self._validate_penalties(penalties)
        assignments = ", ".join(f"{field} = ?" for field in ROUND_FIELDS)
        with self.transaction() as conn:
            cursor = conn.execute(f"UPDATE rounds SET {assignments} WHERE id = ?", (*(clean[f] for f in ROUND_FIELDS), round_id))
            if cursor.rowcount != 1:
                raise DatabaseError(f"Round not found: {round_id}")
            if penalties is not None or clear_penalties:
                conn.execute("DELETE FROM round_penalties WHERE round_id = ?", (round_id,))
                if penalty_values is not None:
                    conn.executemany("INSERT INTO round_penalties(round_id, category, strokes) VALUES (?, ?, ?)", ((round_id, k, v) for k, v in penalty_values.items()))

    def delete_round(self, round_id: str) -> bool:
        with self.transaction() as conn:
            cursor = conn.execute("DELETE FROM rounds WHERE id = ?", (round_id,))
        return cursor.rowcount == 1

    def save_club_distance(self, club_name: str, average_distance_yd: float | None, longest_distance_yd: float | None) -> None:
        if club_name not in CLUB_NAMES:
            raise ValidationError("club_name must be one of the documented clubs")
        for field, value in (("average_distance_yd", average_distance_yd), ("longest_distance_yd", longest_distance_yd)):
            if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0):
                raise ValidationError(f"{field} must be a finite nonnegative distance in yd")
        if average_distance_yd is None and longest_distance_yd is None:
            self.connection.execute("DELETE FROM club_distances WHERE club_name = ?", (club_name,))
            return
        if average_distance_yd is not None and longest_distance_yd is not None and longest_distance_yd < average_distance_yd:
            raise ValidationError("longest_distance_yd cannot be shorter than average_distance_yd")
        self.connection.execute("""INSERT INTO club_distances VALUES (?, ?, ?)
            ON CONFLICT(club_name) DO UPDATE SET average_distance_yd=excluded.average_distance_yd,
            longest_distance_yd=excluded.longest_distance_yd""", (club_name, average_distance_yd, longest_distance_yd))

    def get_club_distances(self) -> list[dict[str, Any]]:
        stored = {row["club_name"]: dict(row) for row in self.connection.execute("SELECT * FROM club_distances")}
        return [stored.get(name, {"club_name": name, "average_distance_yd": None, "longest_distance_yd": None}) for name in CLUB_NAMES]

    def get_user_preferences(self) -> dict[str, str | None]:
        row = self.connection.execute(
            "SELECT golfer_handedness FROM user_preferences WHERE preference_id = 1"
        ).fetchone()
        return {"golfer_handedness": row["golfer_handedness"] if row else None}

    def save_user_preferences(self, golfer_handedness: str | None) -> None:
        if golfer_handedness not in HANDEDNESS_OPTIONS | {None}:
            raise ValidationError("golfer_handedness must be 'right', 'left', or None")
        self.connection.execute(
            """INSERT INTO user_preferences(preference_id, golfer_handedness)
               VALUES (1, ?)
               ON CONFLICT(preference_id) DO UPDATE SET
               golfer_handedness = excluded.golfer_handedness""",
            (golfer_handedness,),
        )

    def backup_to(self, destination: str | Path) -> None:
        destination_path = Path(destination).resolve()
        source_path = Path(self.path).resolve() if self.path != ":memory:" else None
        if source_path is not None and destination_path == source_path:
            raise ValidationError("Backup destination must differ from the active database file")
        if not destination_path.parent.exists():
            raise DatabaseError(f"Backup directory does not exist: {destination_path.parent}")
        file_descriptor, temporary_name = tempfile.mkstemp(
            prefix=f".{destination_path.name}.", suffix=".tmp", dir=destination_path.parent
        )
        os.close(file_descriptor)
        target = sqlite3.connect(temporary_name)
        try:
            self.connection.backup(target)
            check = target.execute("PRAGMA quick_check").fetchone()[0]
            if check != "ok":
                raise DatabaseError(f"SQLite backup verification failed: {check}")
            target.close()
            os.replace(temporary_name, destination_path)
        except Exception:
            target.close()
            try:
                os.unlink(temporary_name)
            except FileNotFoundError:
                pass
            raise
