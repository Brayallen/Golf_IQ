"""Pure calculations over records returned by :mod:`database`.

Each aggregate uses the shape ``{"value": ..., "sample_size": ..., 
"sample_unit": ..., "unit": ...}``. Missing/zero-denominator values use
``None`` while retaining the denominator sample size. Values are not rounded;
formatting belongs to the UI. Trends use per-round observations, independently
filtered for each metric, and compare the latest five with the preceding five.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from math import isfinite
from typing import Any

Round = Mapping[str, Any]
Metric = dict[str, Any]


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


def _ratio(numerator: float, denominator: float) -> float | None:
    if denominator <= 0:
        return None
    return numerator / denominator * 100


def calculate_statistics(rounds: Iterable[Round]) -> dict[str, Any]:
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
    return {"metrics": metrics, "trends": calculate_trends(records)}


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
