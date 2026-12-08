"""Threshold-based practice recommendations built on shared statistics."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from math import isfinite
from typing import Any, Literal

from calculations.drills import get_drills


@dataclass(frozen=True)
class RecommendationRule:
    """Configurable threshold and sample requirements for one golf metric."""

    label: str
    metric_key: str
    threshold: float
    operator: Literal["<", ">"]
    minimum_sample_size: int
    sample_unit: str
    unit: str
    sample_metric_keys: tuple[str, ...]
    practice_recommendation: str

    def __post_init__(self) -> None:
        if not isfinite(self.threshold):
            raise ValueError("Recommendation thresholds must be finite.")
        if (
            isinstance(self.minimum_sample_size, bool)
            or not isinstance(self.minimum_sample_size, int)
            or self.minimum_sample_size < 0
        ):
            raise ValueError("Minimum sample sizes must be nonnegative integers.")
        if self.operator not in ("<", ">"):
            raise ValueError("Recommendation operators must be '<' or '>'.")


RECOMMENDATION_RULES: dict[str, RecommendationRule] = {
    "putting": RecommendationRule(
        label="Putts per hole",
        metric_key="putts_per_hole",
        threshold=2.0,
        operator=">",
        minimum_sample_size=3,
        sample_unit="rounds with recorded putting",
        unit="putts/hole",
        sample_metric_keys=("putts_per_9_hole_round", "putts_per_18_hole_round"),
        practice_recommendation=(
            "Practice lag putting from varied distances and focus on leaving the "
            "first putt close to the hole."
        ),
    ),
    "driving": RecommendationRule(
        label="Fairway accuracy",
        metric_key="fairway_accuracy_pct",
        threshold=40.0,
        operator="<",
        minimum_sample_size=20,
        sample_unit="eligible fairway opportunities",
        unit="%",
        sample_metric_keys=("fairway_accuracy_pct",),
        practice_recommendation=(
            "Practice a repeatable tee-shot routine and choose targets that favor "
            "your reliable shot shape."
        ),
    ),
    "approach": RecommendationRule(
        label="Greens in regulation",
        metric_key="gir_pct",
        threshold=25.0,
        operator="<",
        minimum_sample_size=20,
        sample_unit="holes with recorded GIR",
        unit="%",
        sample_metric_keys=("gir_pct",),
        practice_recommendation=(
            "Practice iron shots to specific green targets and prioritize "
            "consistent contact and direction."
        ),
    ),
    "penalties": RecommendationRule(
        label="Penalty strokes per 18-hole equivalent",
        metric_key="penalties_18_hole_equivalent",
        threshold=1.0,
        operator=">",
        minimum_sample_size=3,
        sample_unit="rounds with recorded penalties",
        unit="strokes/18-hole equivalent",
        sample_metric_keys=(
            "penalties_per_9_hole_round",
            "penalties_per_18_hole_round",
        ),
        practice_recommendation=(
            "Review penalty patterns and choose conservative targets when "
            "trouble is in play."
        ),
    ),
    "short_game": RecommendationRule(
        label="Up-and-down success",
        metric_key="up_and_down_pct",
        threshold=30.0,
        operator="<",
        minimum_sample_size=10,
        sample_unit="up-and-down attempts",
        unit="%",
        sample_metric_keys=("up_and_down_pct",),
        practice_recommendation=(
            "Practice chips and pitches from varied lies, aiming to leave "
            "makeable putts."
        ),
    ),
    "bunker_play": RecommendationRule(
        label="Sand save success",
        metric_key="sand_save_pct",
        threshold=20.0,
        operator="<",
        minimum_sample_size=10,
        sample_unit="bunker visits",
        unit="%",
        sample_metric_keys=("sand_save_pct",),
        practice_recommendation=(
            "Practice bunker shots from different lies and focus on consistent "
            "sand contact and landing targets."
        ),
    ),
}

THREE_PUTT_DRILL_MINIMUM_HOLES = 18
THREE_PUTT_DRILL_THRESHOLD_PCT = 10.0
DRILL_IDS_BY_RULE = {
    "putting": ("lag-putt-ladder", "short-putt-gate"),
    "approach": ("approach-targets", "iron-contact-line", "carry-distance-ladder"),
    "short_game": ("chip-landing-circle", "pitch-distance-ladder", "up-and-down-challenge"),
    "bunker_play": ("bunker-entry-line", "bunker-distance-zones"),
    "penalties": ("dispersion-corridor", "course-management-options", "alignment-stick-routine"),
}


def _sample_size(
    metrics: Mapping[str, Mapping[str, Any]],
    rule: RecommendationRule,
) -> int:
    total = 0
    for metric_key in rule.sample_metric_keys:
        metric = metrics.get(metric_key)
        if metric is None:
            continue
        size = metric.get("sample_size", 0)
        if isinstance(size, bool) or not isinstance(size, int) or size < 0:
            raise ValueError(f"{metric_key} sample_size must be a nonnegative integer.")
        total += size
    return total


def _display_value(value: float | int | None, unit: str) -> str:
    if value is None:
        return "N/A"
    rendered = f"{value:.1f}"
    return f"{rendered}%" if unit == "%" else f"{rendered} {unit}"


def _direction_pattern(
    statistics: Mapping[str, Any],
    pattern_key: str,
) -> Mapping[str, Any]:
    patterns = statistics.get("directional_patterns", {})
    if not isinstance(patterns, Mapping):
        return {}
    pattern = patterns.get(pattern_key, {})
    return pattern if isinstance(pattern, Mapping) else {}


def _driving_pattern_text(pattern: Mapping[str, Any]) -> str:
    direction = pattern.get("dominant_direction")
    if direction is not None:
        percentages = pattern.get("percentages", {})
        percentage = percentages.get(direction) if isinstance(percentages, Mapping) else None
        share = f"{percentage:.1f}%" if isinstance(percentage, (int, float)) else "a dominant share"
        return (
            f"Dominant {direction}-side fairway miss: {share} of "
            f"{pattern.get('sample_size', 0)} classified missed fairways across "
            f"{pattern.get('complete_rounds', 0)} complete rounds."
        )
    if pattern.get("status") == "balanced":
        return "Directional fairway misses are sufficiently recorded but no single direction dominates."
    return "Directional fairway data is insufficient; general accuracy practice is suggested."


def _approach_pattern_text(pattern: Mapping[str, Any]) -> str:
    direction = pattern.get("dominant_direction")
    if direction is not None:
        percentages = pattern.get("percentages", {})
        percentage = percentages.get(direction) if isinstance(percentages, Mapping) else None
        share = f"{percentage:.1f}%" if isinstance(percentage, (int, float)) else "a dominant share"
        return (
            f"Dominant {direction} green miss: {share} of "
            f"{pattern.get('sample_size', 0)} classified missed greens across "
            f"{pattern.get('complete_rounds', 0)} complete rounds."
        )
    if pattern.get("status") == "balanced":
        return "Directional green misses are sufficiently recorded but no single direction dominates."
    return "Directional green data is insufficient; general approach practice is suggested."


def _ball_flight_summary(statistics: Mapping[str, Any]) -> tuple[str | None, int]:
    summary = statistics.get("ball_flight", {})
    if not isinstance(summary, Mapping):
        return None, 0
    flight = summary.get("common_flight")
    sample_size = summary.get("sample_size", 0)
    if flight not in {"straight", "push", "pull", "slice", "hook", "fade", "draw"}:
        return None, 0
    if isinstance(sample_size, bool) or not isinstance(sample_size, int) or sample_size < 1:
        return None, 0
    return flight, sample_size


def _driving_potential_factors(
    pattern: Mapping[str, Any],
    *,
    golfer_handedness: str | None,
    ball_flight: str | None,
    ball_flight_sample_size: int,
) -> list[str]:
    direction = pattern.get("dominant_direction")
    if direction not in {"left", "right"}:
        return [
            "Check alignment and clubface start direction during practice; the available fairway data does not establish a mechanical cause."
        ]
    factors = [
        "Alignment, clubface direction, and swing path are possible factors to review; directional misses alone do not prove a swing fault."
    ]
    if golfer_handedness is None:
        factors.append(
            "Golfer handedness is not set, so handedness-specific possibilities are not inferred."
        )
        return factors
    if ball_flight is None:
        factors.append(
            "Typical ball flight is not recorded, so compare start direction and curvature during practice before changing mechanics."
        )
        return factors

    push_side = "right" if golfer_handedness == "right" else "left"
    pull_side = "left" if golfer_handedness == "right" else "right"
    push_flights = {"push", "slice", "fade"}
    pull_flights = {"pull", "hook", "draw"}
    if direction == push_side and ball_flight in push_flights:
        possible_pattern = "a push-side start or curvature"
    elif direction == pull_side and ball_flight in pull_flights:
        possible_pattern = "a pull-side start or curvature"
    else:
        possible_pattern = "a setup, target, face, or path pattern worth checking"
    factors.append(
        f"For a {golfer_handedness}-handed golfer, the recorded {ball_flight} flight "
        f"({ball_flight_sample_size} rounds) and "
        f"{direction}-side miss could be consistent with {possible_pattern}; this is a practice hypothesis, not a diagnosis."
    )
    return factors


def _three_putt_pattern(statistics: Mapping[str, Any]) -> tuple[bool, str]:
    metrics = statistics.get("metrics", {})
    metric = metrics.get("three_putt_pct", {}) if isinstance(metrics, Mapping) else {}
    if not isinstance(metric, Mapping):
        return False, "Three-putt frequency is unavailable."
    value = metric.get("value")
    sample_size = metric.get("sample_size", 0)
    if (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and isfinite(value)
        and isinstance(sample_size, int)
        and not isinstance(sample_size, bool)
        and sample_size >= THREE_PUTT_DRILL_MINIMUM_HOLES
        and value >= THREE_PUTT_DRILL_THRESHOLD_PCT
    ):
        return True, (
            f"Three-or-more-putt holes occur on {value:.1f}% of "
            f"{sample_size} holes with recorded putting distribution."
        )
    if not isinstance(sample_size, int) or isinstance(sample_size, bool) or sample_size < THREE_PUTT_DRILL_MINIMUM_HOLES:
        return False, (
            f"Three-putt pattern needs {THREE_PUTT_DRILL_MINIMUM_HOLES} holes with "
            f"recorded putting distribution; {sample_size if isinstance(sample_size, int) else 0} recorded."
        )
    return False, "No sufficiently sampled frequent three-putt pattern was identified."


def _drills_for_recommendation(
    rule_id: str,
    statistics: Mapping[str, Any],
    driving_pattern: Mapping[str, Any],
    approach_pattern: Mapping[str, Any],
) -> list[dict[str, Any]]:
    if rule_id == "driving":
        direction = driving_pattern.get("dominant_direction")
        if direction == "right":
            drill_ids = ("alignment-stick-routine", "clubface-start-line", "swing-path-window")
        elif direction == "left":
            drill_ids = ("alignment-stick-routine", "clubface-start-line")
        else:
            drill_ids = ("fairway-lane", "alignment-stick-routine")
    elif rule_id == "approach":
        direction = approach_pattern.get("dominant_direction")
        if direction == "short":
            drill_ids = ("approach-targets", "carry-distance-ladder", "iron-contact-line")
        elif direction == "long":
            drill_ids = (
                "club-selection-carry-check",
                "carry-distance-ladder",
                "course-management-options",
            )
        else:
            drill_ids = DRILL_IDS_BY_RULE.get(
                rule_id,
                ("fairway-lane", "alignment-stick-routine"),
            )
    elif rule_id == "putting":
        frequent_three_putts, _ = _three_putt_pattern(statistics)
        drill_ids = (
            ("lag-putt-ladder", "short-putt-gate")
            if frequent_three_putts
            else ("short-putt-gate", "lag-putt-ladder")
        )
    else:
        drill_ids = DRILL_IDS_BY_RULE[rule_id]
    return get_drills(drill_ids)


def _performance_pattern(
    rule_id: str,
    statistics: Mapping[str, Any],
    driving_pattern: Mapping[str, Any],
    approach_pattern: Mapping[str, Any],
) -> str:
    if rule_id == "driving":
        return _driving_pattern_text(driving_pattern)
    if rule_id == "approach":
        return _approach_pattern_text(approach_pattern)
    if rule_id == "putting":
        return _three_putt_pattern(statistics)[1]
    if rule_id == "penalties":
        return "Recorded penalty strokes are summarized per 18-hole equivalent."
    if rule_id == "short_game":
        return "Recorded up-and-down attempts and successes are included in this evaluation."
    if rule_id == "bunker_play":
        return "Recorded bunker visits and sand saves are included in this evaluation."
    return "The recorded statistic crossed its configured recommendation threshold."


def _potential_factors(
    rule_id: str,
    driving_pattern: Mapping[str, Any],
    approach_pattern: Mapping[str, Any],
    *,
    golfer_handedness: str | None,
    ball_flight: str | None,
    ball_flight_sample_size: int,
) -> list[str]:
    if rule_id == "driving":
        return _driving_potential_factors(
            driving_pattern,
            golfer_handedness=golfer_handedness,
            ball_flight=ball_flight,
            ball_flight_sample_size=ball_flight_sample_size,
        )
    if rule_id == "approach":
        direction = approach_pattern.get("dominant_direction")
        if direction == "short":
            return [
                "Short-side misses can be consistent with a carry-distance or landing-zone mismatch; check club selection and carry numbers without assuming a single cause."
            ]
        if direction == "long":
            return [
                "Long-side misses can be consistent with a carry-distance or club-selection mismatch; compare actual carry and target choice before changing mechanics."
            ]
        if direction in {"left", "right"}:
            return [
                f"A repeated {direction}-side miss can make alignment and start direction worth checking; the miss pattern alone does not confirm a swing fault."
            ]
        return [
            "Target selection, carry calibration, and contact are possible areas to check; round-level misses do not establish their cause."
        ]
    factors = {
        "putting": [
            "Pace control and first-putt distance are practice areas; the recorded totals do not identify a specific stroke mechanic."
        ],
        "penalties": [
            "Shot dispersion and target choices near hazards may be worth reviewing; the data does not establish why a penalty occurred."
        ],
        "short_game": [
            "Landing-spot choice and touch from varied lies are possible practice areas, not confirmed causes."
        ],
        "bunker_play": [
            "Bunker entry point and distance control are possible practice areas, not confirmed causes."
        ],
    }
    return factors.get(rule_id, ["Review the recorded statistic and practice the related skill."])


def generate_recommendations(
    statistics: Mapping[str, Any],
    *,
    rules: Mapping[str, RecommendationRule] | None = None,
    golfer_handedness: str | None = None,
) -> dict[str, Any]:
    """Evaluate Doug's calculated metrics without recalculating their formulas.

    ``statistics`` is the result of ``calculate_statistics(rounds)``. The return
    value contains every rule under ``evaluations`` and a non-ranked list of
    triggered entries under ``recommendations``. Each evaluation includes its
    value, threshold, sample size, status, and practice recommendation.

    Pass a replacement ``rules`` mapping (or edit ``RECOMMENDATION_RULES``) to
    configure thresholds or minimum sample sizes. No category is labeled a
    strength; an untriggered rule is simply reported as having no recommendation.
    """
    metric_results = statistics.get("metrics")
    if not isinstance(metric_results, Mapping):
        raise ValueError("statistics must contain a metrics mapping.")

    if golfer_handedness not in {None, "right", "left"}:
        raise ValueError("golfer_handedness must be 'right', 'left', or None.")

    active_rules = RECOMMENDATION_RULES if rules is None else rules
    driving_pattern = _direction_pattern(statistics, "fairway_misses")
    approach_pattern = _direction_pattern(statistics, "green_misses")
    ball_flight, ball_flight_sample_size = _ball_flight_summary(statistics)
    evaluations: dict[str, dict[str, Any]] = {}
    triggered: list[dict[str, Any]] = []
    for rule_id, rule in active_rules.items():
        if not isinstance(rule, RecommendationRule):
            raise ValueError(f"Rule {rule_id!r} must be a RecommendationRule.")
        metric = metric_results.get(rule.metric_key)
        if metric is None:
            metric = {}
        if not isinstance(metric, Mapping):
            raise ValueError(f"{rule.metric_key} must be a metric mapping.")

        value = metric.get("value")
        if value is not None and (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not isfinite(value)
        ):
            raise ValueError(f"{rule.metric_key} value must be finite or None.")

        sample_size = _sample_size(metric_results, rule)
        if sample_size < rule.minimum_sample_size:
            status = "insufficient_data"
            message = "Not enough data yet"
        elif value is None:
            status = "unavailable"
            message = "N/A"
        else:
            meets_threshold = (
                value > rule.threshold
                if rule.operator == ">"
                else value < rule.threshold
            )
            status = "recommendation" if meets_threshold else "no_recommendation"
            message = (
                "Practice recommendation"
                if meets_threshold
                else "No recommendation triggered"
            )

        threshold_number = f"{rule.threshold:.1f}"
        threshold_display = (
            f"{rule.operator} {threshold_number}%"
            if rule.unit == "%"
            else f"{rule.operator} {threshold_number} {rule.unit}"
        )
        evaluation = {
            "label": rule.label,
            "metric_key": rule.metric_key,
            "value": value,
            "value_display": _display_value(value, rule.unit),
            "unit": rule.unit,
            "threshold": rule.threshold,
            "threshold_operator": rule.operator,
            "threshold_display": threshold_display,
            "sample_size": sample_size,
            "sample_unit": rule.sample_unit,
            "minimum_sample_size": rule.minimum_sample_size,
            "recommendation_status": status,
            "message": message,
            "practice_recommendation": (
                rule.practice_recommendation
                if status == "recommendation"
                else None
            ),
            "performance_pattern": (
                _performance_pattern(
                    rule_id,
                    statistics,
                    driving_pattern,
                    approach_pattern,
                )
                if status == "recommendation"
                else (
                    "Directional data insufficient"
                    if rule_id == "driving"
                    and driving_pattern.get("status") == "insufficient_data"
                    else _performance_pattern(
                        rule_id,
                        statistics,
                        driving_pattern,
                        approach_pattern,
                    )
                )
            ),
            "why_recommended": (
                f"{rule.label} is {_display_value(value, rule.unit)}, crossing the configured "
                f"threshold {threshold_display} with {sample_size:,} {rule.sample_unit}."
                if status == "recommendation"
                else None
            ),
            "potential_factors": (
                _potential_factors(
                    rule_id,
                    driving_pattern,
                    approach_pattern,
                    golfer_handedness=golfer_handedness,
                    ball_flight=ball_flight,
                    ball_flight_sample_size=ball_flight_sample_size,
                )
                if status == "recommendation"
                else []
            ),
            "golfer_handedness": golfer_handedness,
            "typical_ball_flight": ball_flight,
            "ball_flight_sample_size": ball_flight_sample_size,
            "practice_drills": (
                _drills_for_recommendation(
                    rule_id,
                    statistics,
                    driving_pattern,
                    approach_pattern,
                )
                if status == "recommendation"
                else []
            ),
        }
        evaluations[rule_id] = evaluation
        if status == "recommendation":
            triggered.append(evaluation)

    return {
        "evaluations": evaluations,
        "recommendations": triggered,
        "has_recommendations": bool(triggered),
    }
