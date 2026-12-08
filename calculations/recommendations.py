"""Threshold-based practice recommendations built on shared statistics."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from math import isfinite
from typing import Any, Literal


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


def generate_recommendations(
    statistics: Mapping[str, Any],
    *,
    rules: Mapping[str, RecommendationRule] | None = None,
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

    active_rules = RECOMMENDATION_RULES if rules is None else rules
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
        }
        evaluations[rule_id] = evaluation
        if status == "recommendation":
            triggered.append(evaluation)

    return {
        "evaluations": evaluations,
        "recommendations": triggered,
        "has_recommendations": bool(triggered),
    }
