"""Consistent, responsive drawing helpers for historical time-series charts."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from screens.date_format import format_round_date
from screens.theme import COLORS


@dataclass(frozen=True)
class TimeSeriesLayout:
    width: int
    height: int
    plot_left: float
    plot_right: float
    plot_top: float
    plot_bottom: float
    low: float
    high: float
    ticks: tuple[float, ...]
    tick_digits: int
    point_xs: tuple[float, ...]
    date_label_indices: tuple[int, ...]
    value_label_indices: tuple[int, ...]


def _spaced_indices(count: int, maximum: int) -> tuple[int, ...]:
    if count <= maximum:
        return tuple(range(count))
    if maximum <= 1:
        return ((count - 1) // 2,)
    return tuple(
        sorted(
            {
                round(index * (count - 1) / (maximum - 1))
                for index in range(maximum)
            }
        )
    )


def build_time_series_layout(
    values: Sequence[float],
    *,
    width: int,
    height: int,
) -> TimeSeriesLayout:
    """Calculate padded plot geometry, ticks, and non-overlapping label samples."""
    if not values:
        raise ValueError("At least one time-series value is required.")

    width = max(180, width)
    height = max(170, height)
    plot_left = max(60, min(82, width * 0.2))
    plot_right = width - max(36, min(52, width * 0.12))
    plot_top = 34.0
    plot_bottom = height - 52.0

    minimum, maximum = min(values), max(values)
    spread = maximum - minimum
    if spread == 0:
        spread = max(abs(maximum) * 0.1, 1.0)
    low = minimum - spread * 0.15
    high = maximum + spread * 0.2
    ticks = tuple(low + (high - low) * index / 4 for index in range(5))
    tick_digits = 1
    while len({f"{tick:.{tick_digits}f}" for tick in ticks}) < len(ticks):
        tick_digits += 1

    inset = min(16.0, (plot_right - plot_left) * 0.07)
    first_x, last_x = plot_left + inset, plot_right - inset
    if len(values) == 1:
        point_xs = ((first_x + last_x) / 2,)
    else:
        point_xs = tuple(
            first_x + index * (last_x - first_x) / (len(values) - 1)
            for index in range(len(values))
        )

    point_width = last_x - first_x
    date_label_indices = _spaced_indices(
        len(values),
        max(2, int(point_width // 64) + 1),
    )
    value_label_indices = _spaced_indices(
        len(values),
        max(2, min(5, int(point_width // 92) + 1)),
    )
    return TimeSeriesLayout(
        width=width,
        height=height,
        plot_left=plot_left,
        plot_right=plot_right,
        plot_top=plot_top,
        plot_bottom=plot_bottom,
        low=low,
        high=high,
        ticks=ticks,
        tick_digits=tick_digits,
        point_xs=point_xs,
        date_label_indices=date_label_indices,
        value_label_indices=value_label_indices,
    )


def draw_time_series_chart(
    canvas: Any,
    observations: list[dict[str, Any]],
    unit: str,
) -> None:
    """Draw a labeled, padded time-series chart without changing observation values."""
    canvas.delete("all")
    raw_width = canvas.winfo_width()
    raw_height = canvas.winfo_height()
    width = raw_width if raw_width > 1 else 320
    height = raw_height if raw_height > 1 else 210
    if not observations:
        canvas.create_text(
            width / 2,
            height / 2,
            text="Not enough recorded data",
            fill=COLORS["muted"],
        )
        return

    values = [item["value"] for item in observations]
    layout = build_time_series_layout(values, width=width, height=height)
    points = [
        (
            x,
            layout.plot_bottom
            - (value - layout.low)
            * (layout.plot_bottom - layout.plot_top)
            / (layout.high - layout.low),
        )
        for x, value in zip(layout.point_xs, values)
    ]

    if len(points) > 1:
        canvas.create_polygon(
            points[0][0],
            layout.plot_bottom,
            *[coordinate for point in points for coordinate in point],
            points[-1][0],
            layout.plot_bottom,
            fill=COLORS["sage"],
            outline="",
            stipple="gray75",
        )

    canvas.create_text(
        15,
        (layout.plot_top + layout.plot_bottom) / 2,
        text=unit,
        angle=90,
        fill=COLORS["muted"],
        font=("Avenir Next", 9),
    )
    for tick in layout.ticks:
        y = layout.plot_bottom - (
            (tick - layout.low)
            * (layout.plot_bottom - layout.plot_top)
            / (layout.high - layout.low)
        )
        canvas.create_line(
            layout.plot_left,
            y,
            layout.plot_right,
            y,
            fill=COLORS["sage"],
            width=1,
        )
        canvas.create_line(
            layout.plot_left - 4,
            y,
            layout.plot_left,
            y,
            fill=COLORS["border"],
            width=1,
        )
        canvas.create_text(
            layout.plot_left - 8,
            y,
            text=f"{tick:.{layout.tick_digits}f}",
            anchor="e",
            fill=COLORS["muted"],
            font=("Avenir Next", 9),
        )
    canvas.create_line(
        layout.plot_left,
        layout.plot_top,
        layout.plot_left,
        layout.plot_bottom,
        fill=COLORS["border"],
    )
    canvas.create_line(
        layout.plot_left,
        layout.plot_bottom,
        layout.plot_right,
        layout.plot_bottom,
        fill=COLORS["border"],
    )

    if len(points) > 1:
        canvas.create_line(
            *[coordinate for point in points for coordinate in point],
            fill=COLORS["forest"],
            width=3,
        )

    for index, (x, y) in enumerate(points):
        canvas.create_oval(
            x - 4,
            y - 4,
            x + 4,
            y + 4,
            fill=COLORS["fairway"],
            outline="",
        )
        if index in layout.value_label_indices:
            canvas.create_text(
                x,
                y - 8,
                text=f"{values[index]:.1f}",
                anchor="s",
                fill=COLORS["charcoal"],
                font=("Avenir Next", 9),
            )
    for index in layout.date_label_indices:
        canvas.create_text(
            layout.point_xs[index],
            layout.height - 6,
            text=format_round_date(observations[index]["round_date"]),
            anchor="s",
            fill=COLORS["muted"],
            font=("Avenir Next", 9),
        )
