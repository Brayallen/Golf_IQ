"""Formatting and view-model helpers for the Home/Dashboard screen."""

from collections.abc import Iterable, Mapping
from typing import Any

from calculations.next_round_focus import build_next_round_focus
from calculations.recommendations import generate_recommendations
from calculations.statistics import calculate_observation_series, calculate_statistics


def format_metric(metric: Mapping[str, Any], *, count: bool = False) -> str:
    """Format a calculated metric without changing its calculation precision."""
    value = metric.get("value")
    if value is None:
        return "N/A"
    unit = metric.get("unit", "")
    if count:
        rendered = f"{value:,.0f}"
    else:
        rendered = f"{value:,.1f}"
    if unit == "%":
        return f"{rendered}%"
    if unit == "yd":
        return f"{rendered} yd"
    return f"{rendered} {unit}".strip()


def sample_text(metric: Mapping[str, Any]) -> str:
    """Describe the sample size with its explicit denominator label."""
    return f"Sample: {metric['sample_size']:,} {metric['sample_unit']}"


def build_dashboard_view(
    rounds: Iterable[Mapping[str, Any]],
    *,
    club_distances: Iterable[Mapping[str, Any]] = (),
    golfer_handedness: str | None = None,
) -> dict[str, Any]:
    """Build display-ready statistics and recent rounds from database records."""
    records = list(rounds)
    stats = calculate_statistics(records)
    clubs = list(club_distances)
    recommendations = generate_recommendations(
        stats,
        golfer_handedness=golfer_handedness,
    )
    return {
        "is_empty": not records,
        "metrics": stats["metrics"],
        "trends": stats["trends"],
        "directional_patterns": stats["directional_patterns"],
        "recommendations": recommendations,
        "next_round_focus_has_insufficient_data": any(
            item["recommendation_status"] in {"insufficient_data", "unavailable"}
            for item in recommendations["evaluations"].values()
        ),
        "next_round_focus": build_next_round_focus(
            stats,
            recommendations,
            records,
            clubs,
        ),
        "score_history": calculate_observation_series(records)["score_per_hole"],
        # Database.list_rounds() already orders newest-first.
        "recent_rounds": records[:5],
        "round_count": len(records),
    }
