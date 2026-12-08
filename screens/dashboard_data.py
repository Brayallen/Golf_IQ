"""Formatting and view-model helpers for the Home/Dashboard screen."""

from collections.abc import Iterable, Mapping
from typing import Any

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


def build_dashboard_view(rounds: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Build display-ready statistics and recent rounds from database records."""
    records = list(rounds)
    stats = calculate_statistics(records)
    return {
        "is_empty": not records,
        "metrics": stats["metrics"],
        "trends": stats["trends"],
        "directional_patterns": stats["directional_patterns"],
        "recommendations": generate_recommendations(stats),
        "score_history": calculate_observation_series(records)["score_per_hole"],
        # Database.list_rounds() already orders newest-first.
        "recent_rounds": records[:5],
        "round_count": len(records),
    }
