# Database module

`database.Database(path="golf_data.db")` initializes a local SQLite database. The implementation owns schema creation, input checks, transactions, and record IDs; screens should call this API instead of issuing SQL themselves. Use a context manager or call `close()` when finished.

## Schema

- `rounds`: stable UUID text primary key; ISO round date, optional course, hole count (9 or 18), gross score, and nullable putting, driving, fairway, GIR, approach, short-game, directional-miss, and ball-flight fields. `NULL` means not recorded; numeric zero is a recorded zero. CHECK constraints enforce nonnegative values, valid hole/score bounds, paired fields, metric bounds, and putting-distribution totals.
- `round_penalties`: one row per penalty cause, keyed by `(round_id, category)`, with a cascading foreign key to `rounds`. Penalties are absent (`{}` in returned records) when unrecorded; when recording them, provide all four categories (`water`, `out_of_bounds`, `lost_ball`, `other`), including zeros.
- `club_distances`: one row per club name with nullable average and longest yards. This is a separate user-maintained profile, not round history. The listed default club names are returned even when no measurement is stored.
- `user_preferences`: one optional profile row for golfer handedness (`right` or `left`); an unset preference is returned as `None`.

Directional fairway and green miss counts are nullable nonnegative integers. If any count in a breakdown is provided, its corresponding fairway opportunities/hits or GIR must be recorded. A partial breakdown cannot exceed the known missed count; a complete breakdown must equal it. Round-level `ball_flight` accepts `straight`, `push`, `pull`, `slice`, `hook`, `fade`, or `draw`.

Initialization performs additive, idempotent migrations for existing databases. New optional round fields remain `NULL` for historical records; existing rows and unrelated tables are not recreated or overwritten. The current schema migration sets `PRAGMA user_version` to 2.

## API

- `save_round(data, penalties=None, round_id=None) -> str`: validate and atomically insert a round and optional complete penalty set; returns its stable ID. Supplying the same ID and identical values makes a retry idempotent; reusing it with different values raises `DatabaseError`.
- `get_round(round_id) -> dict | None`, `list_rounds() -> list[dict]`: retrieve round fields and a `penalties` mapping.
- `update_round(round_id, data, penalties=None, clear_penalties=False) -> None`: atomically update all round fields. A penalty mapping replaces its penalty set; `None` preserves the existing set unless `clear_penalties=True`. A missing ID raises `DatabaseError`.
- `delete_round(round_id) -> bool`: delete a round and cascade its penalties.
- `save_club_distance(club_name, average_distance_yd, longest_distance_yd) -> None`: upsert the profile row; both values `None` removes it.
- `get_club_distances() -> list[dict]`: return all supported clubs, with missing profile values as `None`.
- `get_user_preferences() -> dict`: return `{"golfer_handedness": "right" | "left" | None}`.
- `save_user_preferences(golfer_handedness) -> None`: save `right`, `left`, or `None` for an unset preference.
- `backup_to(destination) -> None`: create a consistent SQLite backup using SQLite's backup API, verify it with `quick_check`, then atomically replace the destination. The destination cannot be the active database file.

Invalid caller values raise `ValidationError` before persistence. `DatabaseError` is the base class for persistence errors. If the database file is missing, a new empty database is initialized. If an existing file is unreadable or corrupt, initialization raises `DatabaseError` and does not silently replace it; the app displays recovery guidance. Aggregates are intentionally not stored; calculate them from freshly retrieved round records so edits and deletions cannot leave stale summaries.
