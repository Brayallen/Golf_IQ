"""View-model assembly for historical analysis without recalculating formulas."""

from collections.abc import Iterable, Mapping
from typing import Any

from calculations.statistics import calculate_observation_series, calculate_statistics


SERIES_TITLES = {
    "score_per_hole": ("Score progression", "strokes/hole"),
    "putts_per_hole": ("Putting performance", "putts/hole"),
    "driving_average_yd": ("Driving distance", "yd"),
    "fairway_accuracy_pct": ("Fairway accuracy", "%"),
    "gir_pct": ("Greens in regulation", "%"),
    "three_putt_pct": ("Three-or-more-putt rate", "%"),
    "penalties_per_hole": ("Penalty strokes per hole", "strokes/hole"),
    "up_and_down_pct": ("Up-and-down success", "%"),
    "sand_save_pct": ("Sand-save success", "%"),
}


def build_analysis_view(
    rounds: Iterable[Mapping[str, Any]],
    club_distances: Iterable[Mapping[str, Any]],
) -> dict[str, Any]:
    """Prepare aggregates, chart series, trends, clubs, and round comparisons."""
    records = list(rounds)
    statistics = calculate_statistics(records)
    raw_series = calculate_observation_series(records)
    charts = {
        key: {
            "title": title,
            "unit": unit,
            "observations": raw_series[key],
        }
        for key, (title, unit) in SERIES_TITLES.items()
    }
    observations_by_round = {
        metric: {item["round_id"]: item for item in items}
        for metric, items in raw_series.items()
    }
    comparisons = []
    for round_record in sorted(
        records,
        key=lambda item: (str(item.get("round_date", "")), str(item.get("id", ""))),
        reverse=True,
    ):
        round_id = round_record.get("id")
        comparisons.append({
            "round": round_record,
            "score_per_hole": observations_by_round["score_per_hole"].get(round_id),
            "putts_per_hole": observations_by_round["putts_per_hole"].get(round_id),
            "driving_average_yd": observations_by_round["driving_average_yd"].get(round_id),
            "fairway_accuracy_pct": observations_by_round["fairway_accuracy_pct"].get(round_id),
            "gir_pct": observations_by_round["gir_pct"].get(round_id),
            "penalties_per_hole": observations_by_round["penalties_per_hole"].get(round_id),
        })
    clubs = [
        club for club in club_distances
        if club.get("average_distance_yd") is not None or club.get("longest_distance_yd") is not None
    ]
    return {
        "is_empty": not records,
        "round_count": len(records),
        "metrics": statistics["metrics"],
        "trends": statistics["trends"],
        "charts": charts,
        "comparisons": comparisons[:10],
        "club_distances": clubs,
    }
