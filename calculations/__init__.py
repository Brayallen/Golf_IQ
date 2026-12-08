"""Reusable GolfIQ statistical calculations."""

from .recommendations import (
    RECOMMENDATION_RULES,
    RecommendationRule,
    generate_recommendations,
)
from .statistics import (
    calculate_observation_series,
    calculate_statistics,
    calculate_trends,
    summarize_club_distances,
)

__all__ = [
    "RECOMMENDATION_RULES",
    "RecommendationRule",
    "calculate_observation_series",
    "calculate_statistics",
    "calculate_trends",
    "generate_recommendations",
    "summarize_club_distances",
]
