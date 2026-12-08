"""Deterministic on-course priorities derived from validated coach findings."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from math import isfinite
from typing import Any

from calculations.recommendations import (
    RECOMMENDATION_RULES,
    THREE_PUTT_DRILL_MINIMUM_HOLES,
)
from database import PENALTY_CATEGORIES


MAX_FOCUS_POINTS = 3
_CATEGORY_ORDER = tuple(RECOMMENDATION_RULES)
_CATEGORY_COPY = {
    "putting": ("Prioritize pace on the greens", "putts_per_hole"),
    "driving": ("Prioritize fairways over distance", "fairway_accuracy_pct"),
    "approach": ("Take enough club", "gir_pct"),
    "penalties": ("Keep the ball in play", "penalties_18_hole_equivalent"),
    "short_game": ("Give yourself a makeable putt", "up_and_down_pct"),
    "bunker_play": ("Get safely onto the green", "sand_save_pct"),
}
_TREND_DIRECTIONS = {
    "putting": {
        "putts_per_hole": "increasing",
        "three_putt_pct": "increasing",
    },
    "driving": {"fairway_accuracy_pct": "decreasing"},
    "approach": {"gir_pct": "decreasing"},
    "penalties": {"penalties_per_hole": "increasing"},
    "short_game": {"up_and_down_pct": "decreasing"},
    "bunker_play": {"sand_save_pct": "decreasing"},
}
_PENALTY_LABELS = {
    "water": "Water",
    "out_of_bounds": "Out of bounds",
    "lost_ball": "Lost ball",
    "other": "Other",
}


def _is_finite_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and isfinite(value)
    )


def _format_value(value: float | int | None, unit: str) -> str:
    if value is None:
        return "N/A"
    if unit == "%":
        return f"{value:.1f}%"
    if unit in {"putts/hole", "strokes/hole"}:
        return f"{value:.2f} {unit}"
    return f"{value:.1f} {unit}"


def _metric(
    statistics: Mapping[str, Any],
    metric_key: str,
) -> Mapping[str, Any]:
    metrics = statistics.get("metrics", {})
    if not isinstance(metrics, Mapping):
        return {}
    metric = metrics.get(metric_key, {})
    return metric if isinstance(metric, Mapping) else {}


def _supporting_stat(
    label: str,
    value: str,
    sample_size: int,
    sample_unit: str,
) -> dict[str, str]:
    return {
        "label": label,
        "value": value,
        "sample": f"{sample_size:,} {sample_unit}",
    }


def _directional_pattern(
    statistics: Mapping[str, Any],
    pattern_key: str,
) -> Mapping[str, Any]:
    patterns = statistics.get("directional_patterns", {})
    if not isinstance(patterns, Mapping):
        return {}
    pattern = patterns.get(pattern_key, {})
    return pattern if isinstance(pattern, Mapping) else {}


def _directional_support(
    pattern: Mapping[str, Any],
) -> tuple[str | None, dict[str, str] | None]:
    direction = pattern.get("dominant_direction")
    percentages = pattern.get("percentages", {})
    counts = pattern.get("counts", {})
    if not isinstance(direction, str) or not isinstance(percentages, Mapping):
        return None, None
    share = percentages.get(direction)
    sample_size = pattern.get("sample_size")
    sample_unit = pattern.get("sample_unit")
    complete_rounds = pattern.get("complete_rounds")
    if (
        not _is_finite_number(share)
        or not isinstance(sample_size, int)
        or isinstance(sample_size, bool)
        or not isinstance(sample_unit, str)
        or not isinstance(complete_rounds, int)
        or isinstance(complete_rounds, bool)
    ):
        return None, None
    count = counts.get(direction) if isinstance(counts, Mapping) else None
    if not isinstance(count, int) or isinstance(count, bool):
        return None, None
    return direction, _supporting_stat(
        "Dominant miss pattern",
        f"{direction.title()} ({share:.1f}%; {count:,} misses)",
        sample_size,
        f"{sample_unit} across {complete_rounds:,} complete rounds",
    )


def _penalty_pattern(
    rounds: Iterable[Mapping[str, Any]],
) -> dict[str, Any]:
    complete_breakdowns = []
    for round_record in rounds:
        penalties = round_record.get("penalties")
        if not isinstance(penalties, Mapping) or set(penalties) != set(PENALTY_CATEGORIES):
            continue
        if any(
            not isinstance(value, int)
            or isinstance(value, bool)
            or value < 0
            for value in penalties.values()
        ):
            continue
        complete_breakdowns.append(penalties)

    counts = {
        category: sum(penalties[category] for penalties in complete_breakdowns)
        for category in PENALTY_CATEGORIES
    }
    if len(complete_breakdowns) < RECOMMENDATION_RULES["penalties"].minimum_sample_size:
        return {"counts": counts, "sample_size": len(complete_breakdowns)}

    maximum = max(counts.values(), default=0)
    leaders = [category for category, count in counts.items() if count == maximum]
    dominant = leaders[0] if maximum > 0 and len(leaders) == 1 else None
    return {
        "counts": counts,
        "sample_size": len(complete_breakdowns),
        "dominant_category": dominant,
    }


def _worsening_trend(
    statistics: Mapping[str, Any],
    category: str,
) -> tuple[bool, list[str]]:
    trends = statistics.get("trends", {})
    if not isinstance(trends, Mapping):
        return False, []
    worsening_metrics = []
    for metric_key, expected_direction in _TREND_DIRECTIONS[category].items():
        trend = trends.get(metric_key)
        if (
            isinstance(trend, Mapping)
            and trend.get("direction") == expected_direction
            and isinstance(trend.get("recent_observations"), int)
            and isinstance(trend.get("previous_observations"), int)
            and trend["recent_observations"] >= 3
            and trend["previous_observations"] >= 3
        ):
            worsening_metrics.append(metric_key)
    return bool(worsening_metrics), worsening_metrics


def _trend_support(
    statistics: Mapping[str, Any],
    metric_key: str,
) -> dict[str, str] | None:
    trends = statistics.get("trends", {})
    trend = trends.get(metric_key) if isinstance(trends, Mapping) else None
    if not isinstance(trend, Mapping):
        return None
    recent_mean = trend.get("recent_mean")
    previous_mean = trend.get("previous_mean")
    recent_count = trend.get("recent_observations")
    previous_count = trend.get("previous_observations")
    unit = trend.get("unit")
    if (
        not _is_finite_number(recent_mean)
        or not _is_finite_number(previous_mean)
        or not isinstance(recent_count, int)
        or isinstance(recent_count, bool)
        or not isinstance(previous_count, int)
        or isinstance(previous_count, bool)
        or not isinstance(unit, str)
    ):
        return None
    return _supporting_stat(
        "Recent versus previous trend",
        f"{recent_mean:.2f} {unit} versus {previous_mean:.2f} {unit}",
        recent_count,
        f"recent rounds; previous window: {previous_count:,} rounds",
    )


def _severity_ratio(evaluation: Mapping[str, Any]) -> float:
    value = evaluation.get("value")
    threshold = evaluation.get("threshold")
    operator = evaluation.get("threshold_operator")
    if (
        not _is_finite_number(value)
        or not _is_finite_number(threshold)
        or operator not in {"<", ">"}
    ):
        return 0.0
    difference = value - threshold if operator == ">" else threshold - value
    return max(0.0, difference) / max(abs(threshold), 1.0)


def _goal(
    category: str,
    evaluation: Mapping[str, Any],
    statistics: Mapping[str, Any],
) -> str:
    if category == "penalties":
        metric = _metric(statistics, "penalties_per_hole")
        value = metric.get("value")
        if _is_finite_number(value):
            baseline = _format_value(value, "strokes/hole")
            return (
                f"Aim for fewer penalty strokes per hole than your recorded "
                f"baseline of {baseline}. This rate-based goal works for either "
                "9-hole or 18-hole rounds."
            )

    _, metric_key = _CATEGORY_COPY[category]
    metric = _metric(statistics, metric_key)
    value = metric.get("value", evaluation.get("value"))
    unit = metric.get("unit", evaluation.get("unit", ""))
    baseline = _format_value(value, unit)
    comparison = "below" if evaluation.get("threshold_operator") == ">" else "above"
    measure = {
        "putting": "putts per hole",
        "driving": "fairway accuracy",
        "approach": "greens in regulation",
        "short_game": "up-and-down success",
        "bunker_play": "sand-save success",
    }[category]
    return (
        f"Aim to finish {comparison} your recorded {measure} baseline of "
        f"{baseline}. Compare rates rather than fixed counts on 9-hole or "
        "18-hole rounds."
    )


def _focus_copy(
    category: str,
    statistics: Mapping[str, Any],
    penalty_pattern: Mapping[str, Any],
    club_profile_count: int,
) -> tuple[str, str]:
    title, _ = _CATEGORY_COPY[category]
    if category == "putting":
        return (
            title,
            "On longer putts, prioritize leaving a manageable second putt "
            "instead of trying to hole every first putt.",
        )
    if category == "driving":
        direction, _ = _directional_support(
            _directional_pattern(statistics, "fairway_misses")
        )
        if direction:
            return (
                title,
                f"Choose a comfortable tee-shot club and target that leave room "
                f"on your recorded {direction}-side miss; prioritize keeping "
                "the ball in play.",
            )
        return (
            title,
            "Choose a comfortable tee-shot club and a wide target that favors "
            "keeping the ball in play over extra distance.",
        )
    if category == "approach":
        direction, _ = _directional_support(
            _directional_pattern(statistics, "green_misses")
        )
        if direction == "short":
            title = "Take enough club"
        elif direction:
            title = "Favor the safer side of the green"
        if club_profile_count:
            strategy = (
                "Compare the target with your recorded club-distance profile, "
                "lie, and course conditions; favor the center of the green. "
                "Your profile does not identify distances as carry."
            )
        else:
            strategy = (
                "Favor the center of the green and account for the lie and "
                "course conditions before choosing a club."
            )
        if direction:
            strategy = (
                f"Allow for your recorded {direction} miss. " + strategy
            )
        return title, strategy
    if category == "penalties":
        dominant = penalty_pattern.get("dominant_category")
        strategies = {
            "water": "Choose a target and club that leave room away from water.",
            "out_of_bounds": "Favor a tee-shot line and club that leave room from out of bounds.",
            "lost_ball": "Favor a wider target and avoid lines where a small miss may lose the ball.",
            "other": "Review the situations recorded as other penalties and choose a safer target.",
        }
        return (
            title,
            strategies.get(
                dominant,
                "When trouble is in play, choose a conservative target and a "
                "club that keeps the ball in play.",
            ),
        )
    if category == "short_game":
        return (
            "Give yourself a makeable putt",
            "Choose a reliable chip or pitch that gets safely onto the green "
            "and leaves a manageable putt.",
        )
    return (
        "Get safely onto the green",
        "Prioritize a safe bunker exit and a manageable next shot over a "
        "difficult recovery attempt.",
    )


def build_next_round_focus(
    statistics: Mapping[str, Any],
    recommendations: Mapping[str, Any],
    rounds: Iterable[Mapping[str, Any]] = (),
    club_distances: Iterable[Mapping[str, Any]] = (),
) -> list[dict[str, Any]]:
    """Build up to three distinct priorities from currently eligible findings.

    Cross-category priority uses normalized threshold severity, capped sample
    support, valid worsening trends, and validated directional/penalty patterns.
    """
    evaluations = recommendations.get("evaluations", {})
    if not isinstance(evaluations, Mapping):
        return []

    records = list(rounds)
    club_count = sum(
        1
        for club in club_distances
        if club.get("average_distance_yd") is not None
        or club.get("longest_distance_yd") is not None
    )
    penalty_pattern = _penalty_pattern(records)
    candidates = []

    for category in _CATEGORY_ORDER:
        evaluation = evaluations.get(category)
        if (
            not isinstance(evaluation, Mapping)
            or evaluation.get("recommendation_status") != "recommendation"
        ):
            continue
        _, metric_key = _CATEGORY_COPY[category]
        metric = _metric(statistics, metric_key)
        value = metric.get("value", evaluation.get("value"))
        unit = metric.get("unit", evaluation.get("unit", ""))
        sample_size = evaluation.get("sample_size", 0)
        sample_unit = evaluation.get("sample_unit", "recorded opportunities")
        minimum_sample_size = evaluation.get("minimum_sample_size", 0)
        if (
            not _is_finite_number(value)
            or not isinstance(sample_size, int)
            or isinstance(sample_size, bool)
            or sample_size < 0
            or not isinstance(sample_unit, str)
            or not isinstance(minimum_sample_size, int)
            or isinstance(minimum_sample_size, bool)
            or minimum_sample_size < 0
        ):
            continue

        support = [
            _supporting_stat(
                evaluation.get("label", category.replace("_", " ").title()),
                _format_value(value, unit),
                sample_size,
                sample_unit,
            )
        ]
        if category == "putting":
            three_putt_metric = _metric(statistics, "three_putt_pct")
            three_putt_value = three_putt_metric.get("value")
            three_putt_sample = three_putt_metric.get("sample_size", 0)
            if (
                _is_finite_number(three_putt_value)
                and isinstance(three_putt_sample, int)
                and not isinstance(three_putt_sample, bool)
                and three_putt_sample >= THREE_PUTT_DRILL_MINIMUM_HOLES
            ):
                support.append(
                    _supporting_stat(
                        "Three-or-more-putt rate",
                        _format_value(three_putt_value, "%"),
                        three_putt_sample,
                        "holes with recorded putting distribution",
                    )
                )
        elif category == "driving":
            drive_metric = _metric(statistics, "driving_average_yd")
            drive_value = drive_metric.get("value")
            if _is_finite_number(drive_value):
                support.append(
                    _supporting_stat(
                        "Weighted driving average",
                        _format_value(drive_value, "yd"),
                        drive_metric.get("sample_size", 0),
                        drive_metric.get("sample_unit", "measured drives"),
                    )
                )
            _, direction_stat = _directional_support(
                _directional_pattern(statistics, "fairway_misses")
            )
            if direction_stat:
                support.append(direction_stat)
        elif category == "approach":
            _, direction_stat = _directional_support(
                _directional_pattern(statistics, "green_misses")
            )
            if direction_stat:
                support.append(direction_stat)
            if club_count:
                support.append({
                    "label": "Recorded club-distance profile",
                    "value": f"{club_count:,} clubs with average and/or longest distances",
                    "sample": "yards; carry versus total distance is not specified",
                })
        elif category == "penalties":
            dominant_penalty = penalty_pattern.get("dominant_category")
            penalty_sample = penalty_pattern.get("sample_size", 0)
            if dominant_penalty:
                count = penalty_pattern["counts"][dominant_penalty]
                support.append(
                    _supporting_stat(
                        "Most recorded penalty category",
                        f"{_PENALTY_LABELS[dominant_penalty]} ({count:,} strokes)",
                        penalty_sample,
                        "rounds with complete penalty categories",
                    )
                )

        worsening, worsening_metrics = _worsening_trend(statistics, category)
        if worsening_metrics:
            trend_stat = _trend_support(statistics, worsening_metrics[0])
            if trend_stat:
                support.append(trend_stat)
        pattern_support = category in {"driving", "approach"} and (
            _directional_pattern(
                statistics,
                "fairway_misses" if category == "driving" else "green_misses",
            ).get("dominant_direction")
            is not None
        )
        pattern_support = pattern_support or (
            category == "penalties"
            and penalty_pattern.get("dominant_category") is not None
        )
        sample_factor = (
            min(2.0, sample_size / minimum_sample_size)
            if minimum_sample_size > 0
            else 1.0
        )
        score = (
            _severity_ratio(evaluation)
            * sample_factor
            * (1.25 if worsening else 1.0)
            * (1.10 if pattern_support else 1.0)
        )
        reasons = [
            f"{evaluation.get('label', category)} is {_format_value(value, unit)}, "
            f"{'above' if evaluation.get('threshold_operator') == '>' else 'below'} "
            f"its configured threshold of {evaluation.get('threshold_display')} "
            f"with {sample_size:,} {sample_unit}."
        ]
        if worsening:
            metric_labels = {
                "putts_per_hole": "putts per hole",
                "three_putt_pct": "three-or-more-putt rate",
                "fairway_accuracy_pct": "fairway accuracy",
                "gir_pct": "greens in regulation",
                "penalties_per_hole": "penalties per hole",
                "up_and_down_pct": "up-and-down success",
                "sand_save_pct": "sand-save success",
            }
            recent = ", ".join(
                metric_labels.get(key, key) for key in worsening_metrics
            )
            reasons.append(f"A supported recent trend is also worsening for {recent}.")

        focus_title, strategy = _focus_copy(
            category,
            statistics,
            penalty_pattern,
            club_count,
        )
        candidates.append({
            "category": category,
            "title": focus_title,
            "supporting_statistics": support,
            "supporting_sample": (
                f"{sample_size:,} {sample_unit}; minimum "
                f"{minimum_sample_size:,} {sample_unit}"
            ),
            "why_selected": " ".join(reasons),
            "strategy": strategy,
            "goal": _goal(category, evaluation, statistics),
            "_priority_score": score,
        })

    category_order = {category: index for index, category in enumerate(_CATEGORY_ORDER)}
    candidates.sort(
        key=lambda item: (
            -item["_priority_score"],
            category_order[item["category"]],
        )
    )
    focus_points = candidates[:MAX_FOCUS_POINTS]
    for priority, focus_point in enumerate(focus_points, start=1):
        focus_point["priority"] = priority
        del focus_point["_priority_score"]
    return focus_points
