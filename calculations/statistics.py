"""Pure calculations over records returned by :mod:`database`.

Each aggregate uses the shape ``{"value": ..., "sample_size": ..., 
"sample_unit": ..., "unit": ...}``. Missing/zero-denominator values use
``None`` while retaining the denominator sample size. Values are not rounded;
formatting belongs to the UI. Trends use per-round observations, independently
filtered for each metric, and compare the latest five with the preceding five.
Directional patterns use only rounds with a complete, internally consistent
miss breakdown; their evidence and dominance requirements are configurable.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from math import isfinite
from typing import Any

Round = Mapping[str, Any]
Metric = dict[str, Any]


@dataclass(frozen=True)
class DirectionalTendencyRule:
    """Configurable evidence needed to label a miss direction as dominant."""

    minimum_complete_rounds: int = 3
    minimum_classified_misses: int = 10
    dominant_share_pct: float = 55.0
    minimum_lead_pct: float = 15.0

    def __post_init__(self) -> None:
        for name, value in (
            ("minimum_complete_rounds", self.minimum_complete_rounds),
            ("minimum_classified_misses", self.minimum_classified_misses),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a nonnegative integer.")
        for name, value in (
            ("dominant_share_pct", self.dominant_share_pct),
            ("minimum_lead_pct", self.minimum_lead_pct),
        ):
            if not isinstance(value, (int, float)) or not isfinite(value) or not 0 <= value <= 100:
                raise ValueError(f"{name} must be a finite percentage from 0 to 100.")


DIRECTIONAL_TENDENCY_RULES = {
    "fairway_misses": DirectionalTendencyRule(),
    "green_misses": DirectionalTendencyRule(),
}
BALL_FLIGHT_TYPES = ("straight", "push", "pull", "slice", "hook", "fade", "draw")


def _metric(value: float | int | None, sample_size: int, sample_unit: str, unit: str) -> Metric:
    return {
        "value": value,
        "sample_size": sample_size,
        "sample_unit": sample_unit,
        "unit": unit,
    }


def _valid_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and isfinite(value)
    )


def _recorded_penalty_total(round_record: Round) -> int | None:
    penalties = round_record.get("penalties")
    if not penalties:
        return None
    return sum(value for value in penalties.values() if _valid_number(value))


def _chronological(rounds: Iterable[Round]) -> list[Round]:
    """Return rounds oldest-first; IDs make same-date ordering deterministic."""
    return sorted(rounds, key=lambda r: (str(r.get("round_date", "")), str(r.get("id", ""))))


def _mean_total(values: Sequence[float | int]) -> float | None:
    return sum(values) / len(values) if values else None


def _is_count(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _ratio(numerator: float, denominator: float) -> float | None:
    if denominator <= 0:
        return None
    return numerator / denominator * 100


def calculate_statistics(
    rounds: Iterable[Round],
    *,
    directional_rules: Mapping[str, DirectionalTendencyRule] | None = None,
) -> dict[str, Any]:
    """Calculate Section 4 aggregates from ``Database.list_rounds()`` records.

    Returns named metrics and trend summaries. Blank fields are excluded only
    from the affected metric; recorded numeric zero remains included. Percentage
    metrics with a zero denominator have a ``None`` value and sample size zero.
    """
    records = list(rounds)
    scored = [r for r in records if _valid_number(r.get("gross_score")) and _valid_number(r.get("holes_played"))]
    rounds_9 = [r for r in scored if r["holes_played"] == 9]
    rounds_18 = [r for r in scored if r["holes_played"] == 18]
    score_per_hole_values = [r["gross_score"] / r["holes_played"] for r in scored]
    score_per_hole = _mean_total(score_per_hole_values)

    putt_rounds = [r for r in records if _valid_number(r.get("total_putts"))]
    putt_rounds_9 = [r for r in putt_rounds if r.get("holes_played") == 9]
    putt_rounds_18 = [r for r in putt_rounds if r.get("holes_played") == 18]
    putts = sum(r["total_putts"] for r in putt_rounds)
    putt_holes = sum(r["holes_played"] for r in putt_rounds)

    fairway_rounds = [r for r in records if _valid_number(r.get("fairways_hit")) and _valid_number(r.get("fairway_opportunities"))]
    fairway_hits = sum(r["fairways_hit"] for r in fairway_rounds)
    fairway_opportunities = sum(r["fairway_opportunities"] for r in fairway_rounds)

    gir_rounds = [r for r in records if _valid_number(r.get("greens_in_regulation")) and _valid_number(r.get("holes_played"))]
    gir_hits = sum(r["greens_in_regulation"] for r in gir_rounds)
    gir_holes = sum(r["holes_played"] for r in gir_rounds)

    distribution_rounds = [
        r for r in records
        if _valid_number(r.get("three_plus_putt_holes")) and _valid_number(r.get("holes_played"))
    ]
    three_putts = sum(r["three_plus_putt_holes"] for r in distribution_rounds)
    distribution_holes = sum(r["holes_played"] for r in distribution_rounds)

    driving_rounds = [r for r in records if _valid_number(r.get("average_driving_distance_yd")) and _valid_number(r.get("measured_drives"))]
    drive_count = sum(r["measured_drives"] for r in driving_rounds)
    drive_distance_sum = sum(r["average_driving_distance_yd"] * r["measured_drives"] for r in driving_rounds)

    updown_rounds = [r for r in records if _valid_number(r.get("up_and_down_successes")) and _valid_number(r.get("up_and_down_attempts"))]
    updown_successes = sum(r["up_and_down_successes"] for r in updown_rounds)
    updown_attempts = sum(r["up_and_down_attempts"] for r in updown_rounds)

    sand_rounds = [r for r in records if _valid_number(r.get("sand_saves")) and _valid_number(r.get("bunker_visits"))]
    sand_saves = sum(r["sand_saves"] for r in sand_rounds)
    bunker_visits = sum(r["bunker_visits"] for r in sand_rounds)

    penalty_records = [(r, _recorded_penalty_total(r)) for r in records]
    penalty_records = [(r, p) for r, p in penalty_records if p is not None]
    penalties_9 = [(r, p) for r, p in penalty_records if r.get("holes_played") == 9]
    penalties_18 = [(r, p) for r, p in penalty_records if r.get("holes_played") == 18]
    penalty_total = sum(p for _, p in penalty_records)
    penalty_holes = sum(r["holes_played"] for r, _ in penalty_records)
    penalties_per_hole = penalty_total / penalty_holes if penalty_holes else None

    metrics = {
        "score_9_hole": _metric(_mean_total([r["gross_score"] for r in rounds_9]), len(rounds_9), "rounds", "strokes/9-hole round"),
        "score_18_hole": _metric(_mean_total([r["gross_score"] for r in rounds_18]), len(rounds_18), "rounds", "strokes/18-hole round"),
        "score_per_hole": _metric(score_per_hole, len(scored), "rounds", "strokes/hole"),
        "score_18_hole_equivalent": _metric(score_per_hole * 18 if score_per_hole is not None else None, len(scored), "rounds", "strokes/18-hole equivalent"),
        "putts_per_9_hole_round": _metric(_mean_total([r["total_putts"] for r in putt_rounds_9]), len(putt_rounds_9), "rounds", "putts/9-hole round"),
        "putts_per_18_hole_round": _metric(_mean_total([r["total_putts"] for r in putt_rounds_18]), len(putt_rounds_18), "rounds", "putts/18-hole round"),
        "putts_per_hole": _metric(putts / putt_holes if putt_holes else None, putt_holes, "holes", "putts/hole"),
        "fairway_accuracy_pct": _metric(_ratio(fairway_hits, fairway_opportunities), fairway_opportunities, "eligible fairway opportunities", "%"),
        "gir_pct": _metric(_ratio(gir_hits, gir_holes), gir_holes, "holes with recorded GIR", "%"),
        "three_putt_pct": _metric(_ratio(three_putts, distribution_holes), distribution_holes, "holes with recorded putting distribution", "%"),
        "driving_average_yd": _metric(drive_distance_sum / drive_count if drive_count else None, drive_count, "measured drives", "yd"),
        "up_and_down_pct": _metric(_ratio(updown_successes, updown_attempts), updown_attempts, "up-and-down attempts", "%"),
        "sand_save_pct": _metric(_ratio(sand_saves, bunker_visits), bunker_visits, "bunker visits", "%"),
        "penalties_per_9_hole_round": _metric(_mean_total([p for _, p in penalties_9]), len(penalties_9), "rounds with recorded penalties", "strokes/9-hole round"),
        "penalties_per_18_hole_round": _metric(_mean_total([p for _, p in penalties_18]), len(penalties_18), "rounds with recorded penalties", "strokes/18-hole round"),
        "penalties_per_hole": _metric(penalties_per_hole, penalty_holes, "holes with recorded penalties", "strokes/hole"),
        "penalties_18_hole_equivalent": _metric(penalties_per_hole * 18 if penalties_per_hole is not None else None, penalty_holes, "holes with recorded penalties", "strokes/18-hole equivalent"),
        "up_and_down_successes": _metric(updown_successes, updown_attempts, "up-and-down attempts", "successes"),
        "up_and_down_attempts": _metric(updown_attempts, updown_attempts, "up-and-down attempts", "attempts"),
        "sand_saves": _metric(sand_saves, bunker_visits, "bunker visits", "saves"),
        "bunker_visits": _metric(bunker_visits, bunker_visits, "bunker visits", "visits"),
        "penalty_strokes": _metric(penalty_total, len(penalty_records), "rounds with recorded penalties", "strokes"),
        "three_plus_putt_holes": _metric(three_putts, distribution_holes, "holes with recorded putting distribution", "holes"),
    }
    return {
        "metrics": metrics,
        "trends": calculate_trends(records),
        "directional_patterns": calculate_directional_patterns(
            records,
            rules=directional_rules,
        ),
        "ball_flight": summarize_ball_flight(records),
    }


def _directional_summary(
    records: Sequence[Round],
    *,
    name: str,
    fields: Sequence[str],
    directions: Sequence[str],
    sample_unit: str,
    rule: DirectionalTendencyRule,
    total_misses_for_round: Callable[[Round], int | None],
) -> dict[str, Any]:
    counts = dict.fromkeys(directions, 0)
    complete_rounds = 0
    for record in records:
        values = [record.get(field) for field in fields]
        if not all(_is_count(value) for value in values):
            continue
        missed = total_misses_for_round(record)
        if not _is_count(missed) or sum(values) != missed:
            continue
        complete_rounds += 1
        for direction, value in zip(directions, values):
            counts[direction] += value

    sample_size = sum(counts.values())
    percentages = {
        direction: counts[direction] / sample_size * 100 if sample_size else None
        for direction in directions
    }
    enough_data = (
        complete_rounds >= rule.minimum_complete_rounds
        and sample_size >= rule.minimum_classified_misses
    )
    dominant_direction = None
    if enough_data:
        ordered = sorted(directions, key=lambda direction: (-counts[direction], direction))
        first_pct = percentages[ordered[0]]
        second_pct = percentages[ordered[1]] if len(ordered) > 1 else 0.0
        if (
            first_pct is not None
            and first_pct >= rule.dominant_share_pct
            and first_pct - second_pct >= rule.minimum_lead_pct
        ):
            dominant_direction = ordered[0]

    status = (
        "insufficient_data"
        if not enough_data
        else "direction_identified"
        if dominant_direction is not None
        else "balanced"
    )
    return {
        "name": name,
        "status": status,
        "message": (
            "Not enough data yet"
            if status == "insufficient_data"
            else f"Dominant {dominant_direction} miss pattern"
            if dominant_direction is not None
            else "No dominant miss direction identified"
        ),
        "counts": counts,
        "percentages": percentages,
        "dominant_direction": dominant_direction,
        "sample_size": sample_size,
        "sample_unit": sample_unit,
        "complete_rounds": complete_rounds,
        "minimum_complete_rounds": rule.minimum_complete_rounds,
        "minimum_sample_size": rule.minimum_classified_misses,
        "dominant_share_threshold_pct": rule.dominant_share_pct,
        "minimum_lead_pct": rule.minimum_lead_pct,
    }


def calculate_directional_patterns(
    rounds: Iterable[Round],
    *,
    rules: Mapping[str, DirectionalTendencyRule] | None = None,
) -> dict[str, dict[str, Any]]:
    """Summarize complete directional breakdowns without imputing missing data.

    A round contributes only when every direction count is present and the
    breakdown exactly matches the number of missed opportunities. Defaults
    identify a dominant direction after at least 3 complete rounds and 10
    classified misses, with a 55% share and a 15 percentage-point lead.
    """
    records = list(rounds)
    active_rules = dict(DIRECTIONAL_TENDENCY_RULES)
    if rules is not None:
        active_rules.update(rules)
    if not all(
        isinstance(active_rules[name], DirectionalTendencyRule)
        for name in ("fairway_misses", "green_misses")
    ):
        raise ValueError("Directional rules must use DirectionalTendencyRule values.")
    fairway_rule = active_rules["fairway_misses"]
    green_rule = active_rules["green_misses"]
    return {
        "fairway_misses": _directional_summary(
            records,
            name="Fairway misses",
            fields=("fairways_missed_left", "fairways_missed_right", "fairways_missed_other"),
            directions=("left", "right", "other"),
            sample_unit="classified missed fairways",
            rule=fairway_rule,
            total_misses_for_round=lambda record: (
                record.get("fairway_opportunities") - record.get("fairways_hit")
                if _is_count(record.get("fairway_opportunities"))
                and _is_count(record.get("fairways_hit"))
                and record.get("fairways_hit") <= record.get("fairway_opportunities")
                else None
            ),
        ),
        "green_misses": _directional_summary(
            records,
            name="Green misses",
            fields=(
                "greens_missed_left",
                "greens_missed_right",
                "greens_missed_short",
                "greens_missed_long",
                "greens_missed_other",
            ),
            directions=("left", "right", "short", "long", "other"),
            sample_unit="classified missed greens",
            rule=green_rule,
            total_misses_for_round=lambda record: (
                record.get("holes_played") - record.get("greens_in_regulation")
                if _is_count(record.get("holes_played"))
                and _is_count(record.get("greens_in_regulation"))
                and record.get("greens_in_regulation") <= record.get("holes_played")
                else None
            ),
        ),
    }


def summarize_ball_flight(rounds: Iterable[Round]) -> dict[str, Any]:
    """Summarize explicitly recorded typical ball flights; blanks are excluded."""
    counts = {flight: 0 for flight in BALL_FLIGHT_TYPES}
    for record in rounds:
        flight = record.get("ball_flight")
        if isinstance(flight, str) and flight in counts:
            counts[flight] += 1
    sample_size = sum(counts.values())
    percentages = {
        flight: count / sample_size * 100 if sample_size else None
        for flight, count in counts.items()
    }
    common_flight = None
    if sample_size:
        common_flight = min(
            (flight for flight, count in counts.items() if count == max(counts.values())),
            key=BALL_FLIGHT_TYPES.index,
        )
    return {
        "counts": counts,
        "percentages": percentages,
        "common_flight": common_flight,
        "sample_size": sample_size,
        "sample_unit": "rounds with recorded typical ball flight",
    }


def _round_observation(round_record: Round, metric_name: str) -> float | None:
    """Return one comparable observation for a round and trend metric."""
    holes = round_record.get("holes_played")
    if metric_name == "score_per_hole":
        score = round_record.get("gross_score")
        return score / holes if _valid_number(score) and _valid_number(holes) and holes else None
    if metric_name == "putts_per_hole":
        putts = round_record.get("total_putts")
        return putts / holes if _valid_number(putts) and _valid_number(holes) and holes else None
    if metric_name == "driving_average_yd":
        distance, count = round_record.get("average_driving_distance_yd"), round_record.get("measured_drives")
        return distance if _valid_number(distance) and _valid_number(count) and count > 0 else None
    if metric_name == "fairway_accuracy_pct":
        hits, chances = round_record.get("fairways_hit"), round_record.get("fairway_opportunities")
        return hits / chances * 100 if _valid_number(hits) and _valid_number(chances) and chances > 0 else None
    if metric_name == "gir_pct":
        gir = round_record.get("greens_in_regulation")
        return gir / holes * 100 if _valid_number(gir) and _valid_number(holes) and holes > 0 else None
    if metric_name == "three_putt_pct":
        three_putts = round_record.get("three_plus_putt_holes")
        return three_putts / holes * 100 if _valid_number(three_putts) and _valid_number(holes) and holes > 0 else None
    if metric_name == "up_and_down_pct":
        successes, attempts = round_record.get("up_and_down_successes"), round_record.get("up_and_down_attempts")
        return successes / attempts * 100 if _valid_number(successes) and _valid_number(attempts) and attempts > 0 else None
    if metric_name == "sand_save_pct":
        saves, visits = round_record.get("sand_saves"), round_record.get("bunker_visits")
        return saves / visits * 100 if _valid_number(saves) and _valid_number(visits) and visits > 0 else None
    if metric_name == "penalties_per_hole":
        penalty_total = _recorded_penalty_total(round_record)
        return penalty_total / holes if penalty_total is not None and _valid_number(holes) and holes > 0 else None
    return None


TREND_UNITS = {
    "score_per_hole": "strokes/hole",
    "putts_per_hole": "putts/hole",
    "driving_average_yd": "yd",
    "fairway_accuracy_pct": "%",
    "gir_pct": "%",
    "three_putt_pct": "%",
    "up_and_down_pct": "%",
    "sand_save_pct": "%",
    "penalties_per_hole": "strokes/hole",
}


def calculate_trends(rounds: Iterable[Round]) -> dict[str, dict[str, Any]]:
    """Compare each metric's latest five valid rounds with its prior five.

    The result direction is purely numeric (increasing/decreasing/stable), not
    a judgment of good or bad. Metrics retain separate units and are never ranked.
    """
    records = _chronological(rounds)
    trends: dict[str, dict[str, Any]] = {}
    for name, unit in TREND_UNITS.items():
        observations = [
            (round_record, value)
            for round_record in records
            if (value := _round_observation(round_record, name)) is not None
        ]
        previous = observations[-10:-5]
        recent = observations[-5:]
        sufficient = len(previous) >= 3 and len(recent) >= 3
        result: dict[str, Any] = {
            "direction": "insufficient_data",
            "recent_mean": None,
            "previous_mean": None,
            "recent_observations": len(recent),
            "previous_observations": len(previous),
            "unit": unit,
        }
        if sufficient:
            recent_mean = _mean_total([value for _, value in recent])
            previous_mean = _mean_total([value for _, value in previous])
            result.update(
                direction=("increasing" if recent_mean > previous_mean else "decreasing" if recent_mean < previous_mean else "stable"),
                recent_mean=recent_mean,
                previous_mean=previous_mean,
            )
        trends[name] = result
    return trends


def calculate_observation_series(rounds: Iterable[Round]) -> dict[str, list[dict[str, Any]]]:
    """Return chronologically ordered, valid per-round observations for charts.

    Missing values and zero-denominator percentages are omitted metric-by-metric.
    Each series keeps its own unit and dates; consumers should plot each metric
    on its own scale instead of comparing unrelated measures.
    """
    records = _chronological(rounds)
    series: dict[str, list[dict[str, Any]]] = {}
    for metric_name, unit in TREND_UNITS.items():
        observations: list[dict[str, Any]] = []
        for round_record in records:
            value = _round_observation(round_record, metric_name)
            if value is None:
                continue
            observations.append({
                "round_id": round_record.get("id"),
                "round_date": round_record.get("round_date"),
                "value": value,
                "unit": unit,
            })
        series[metric_name] = observations
    return series


def summarize_club_distances(club_distances: Iterable[Round]) -> dict[str, dict[str, Any]]:
    """Expose separately maintained club profiles without inferring from rounds."""
    result: dict[str, dict[str, Any]] = {}
    for club in club_distances:
        name = str(club.get("club_name", ""))
        result[name] = {
            "average_distance": _metric(club.get("average_distance_yd"), int(club.get("average_distance_yd") is not None), "profile entries", "yd"),
            "longest_distance": _metric(club.get("longest_distance_yd"), int(club.get("longest_distance_yd") is not None), "profile entries", "yd"),
        }
    return result
