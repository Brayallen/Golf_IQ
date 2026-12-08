"""Historical charts and comparisons using the shared calculation API."""

from __future__ import annotations

import tkinter as tk
from typing import Any

import customtkinter as ctk

from calculations.recommendations import generate_recommendations
from calculations.statistics import calculate_statistics
from database import Database
from .chart_utils import draw_time_series_chart
from .date_format import format_round_date
from .performance_analysis_data import build_analysis_view
from .theme import COLORS, CORNER_RADIUS, FONT_SIZES, SPACE, ScrollableFrame, font


ANALYSIS_CATEGORY_METRICS = (
    (
        "Scoring",
        (("Average score · 9 holes", "score_9_hole"), ("Average score · 18 holes", "score_18_hole")),
    ),
    (
        "Putting",
        (
            ("Putts · 9-hole rounds", "putts_per_9_hole_round"),
            ("Putts · 18-hole rounds", "putts_per_18_hole_round"),
            ("Three-or-more-putt rate", "three_putt_pct"),
            ("Three-or-more-putt holes", "three_plus_putt_holes"),
        ),
    ),
    ("Driving", (("Weighted driving average", "driving_average_yd"),)),
    ("Approach", (("Greens in regulation", "gir_pct"),)),
    ("Short Game", (("Up-and-down success", "up_and_down_pct"),)),
    ("Bunker Play", (("Sand-save success", "sand_save_pct"),)),
    (
        "Penalties",
        (
            ("Penalties · 9-hole rounds", "penalties_per_9_hole_round"),
            ("Penalties · 18-hole rounds", "penalties_per_18_hole_round"),
            ("Penalties · 18-hole equivalent", "penalties_18_hole_equivalent"),
        ),
    ),
)


class PerformanceAnalysisScreen(ctk.CTkFrame):
    """Shows independent metric series, comparisons, and trend windows."""

    TREND_LABELS = {
        "score_per_hole": "Score per hole",
        "putts_per_hole": "Putts per hole",
        "driving_average_yd": "Driving distance",
        "fairway_accuracy_pct": "Fairway accuracy",
        "gir_pct": "Greens in regulation",
        "three_putt_pct": "Three-or-more-putt rate",
        "penalties_per_hole": "Penalties per hole",
        "up_and_down_pct": "Up-and-down success",
        "sand_save_pct": "Sand-save success",
    }
    TREND_BETTER_DIRECTION = {
        "score_per_hole": "decreasing",
        "putts_per_hole": "decreasing",
        "driving_average_yd": "increasing",
        "fairway_accuracy_pct": "increasing",
        "gir_pct": "increasing",
        "three_putt_pct": "decreasing",
        "penalties_per_hole": "decreasing",
        "up_and_down_pct": "increasing",
        "sand_save_pct": "increasing",
    }

    def __init__(self, master, database: Database):
        super().__init__(master, fg_color=COLORS["ivory"])
        self.database = database
        self._chart_canvases: list[tuple[tk.Canvas, dict[str, Any]]] = []

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=SPACE["xl"], pady=(SPACE["xl"], SPACE["md"]))
        ctk.CTkLabel(
            header,
            text="Performance Analysis",
            text_color=COLORS["forest"],
            font=font(FONT_SIZES["page_title"], "bold"),
        ).pack(side="left", anchor="w")
        ctk.CTkButton(
            header,
            text="Refresh",
            width=90,
            height=36,
            command=self.refresh,
            fg_color=COLORS["forest"],
            hover_color=COLORS["fairway"],
            text_color=COLORS["white"],
            corner_radius=CORNER_RADIUS["control"],
            font=font(FONT_SIZES["body"], "bold"),
        ).pack(side="right")
        self.content = ScrollableFrame(
            self,
            fg_color="transparent",
            scrollbar_button_color=COLORS["fairway"],
            scrollbar_button_hover_color=COLORS["forest"],
        )
        self.content.pack(fill="both", expand=True, padx=SPACE["lg"], pady=(0, SPACE["md"]))
        self.refresh()

    def refresh(self) -> None:
        """Reload round and club data after any saved, edited, or deleted record."""
        for child in self.content.winfo_children():
            child.destroy()
        self._chart_canvases = []
        rounds = self.database.list_rounds()
        statistics = calculate_statistics(rounds)
        recommendations = generate_recommendations(statistics)
        view = build_analysis_view(rounds, self.database.get_club_distances())
        if view["is_empty"]:
            ctk.CTkLabel(
                self.content,
                text="No rounds recorded yet\n\nSave a round to see score, putting, driving, accuracy, and performance trends here.",
                text_color=COLORS["muted"],
                justify="left",
                anchor="w",
                wraplength=720,
                font=font(FONT_SIZES["body"]),
            ).pack(fill="x", padx=SPACE["lg"], pady=SPACE["xl"])
            self._recommendations(recommendations)
            return

        self._summary(view["metrics"], statistics["directional_patterns"])
        charts = list(view["charts"].values())
        if view["club_distances"]:
            charts.append({"title": "Club distance comparison", "unit": "yd", "clubs": view["club_distances"]})
        chart_grid = ctk.CTkFrame(self.content, fg_color="transparent")
        chart_grid.pack(fill="x", padx=2, pady=2)
        chart_grid.grid_columnconfigure(0, weight=1, uniform="analysis_chart")
        chart_grid.grid_columnconfigure(1, weight=1, uniform="analysis_chart")
        for index, chart_data in enumerate(charts):
            card = ctk.CTkFrame(
                chart_grid,
                fg_color=COLORS["white"],
                border_color=COLORS["border"],
                border_width=1,
                corner_radius=CORNER_RADIUS["card"],
            )
            card.grid(row=index // 2, column=index % 2, sticky="nsew", padx=5, pady=5)
            ctk.CTkLabel(
                card,
                text=chart_data["title"],
                text_color=COLORS["forest"],
                font=font(FONT_SIZES["card_title"], "bold"),
            ).pack(anchor="w", padx=SPACE["md"], pady=(SPACE["md"], SPACE["xs"]))
            canvas_height = max(205, 28 * len(chart_data.get("clubs", ())) + 40)
            canvas = tk.Canvas(
                card,
                height=canvas_height,
                background=COLORS["white"],
                highlightthickness=0,
            )
            canvas.pack(fill="x", expand=True, padx=SPACE["sm"], pady=(2, SPACE["sm"]))
            if "clubs" in chart_data:
                canvas.bind("<Configure>", lambda _, c=canvas, data=chart_data: self._draw_club_chart(c, data))
                self._chart_canvases.append((canvas, chart_data))
                self._draw_club_chart(canvas, chart_data)
            else:
                canvas.bind("<Configure>", lambda _, c=canvas, data=chart_data: self._draw_line_chart(c, data))
                self._chart_canvases.append((canvas, chart_data))
                self._draw_line_chart(canvas, chart_data)

        self._trend_table(view["trends"])
        self._round_comparisons(view["comparisons"])
        self._recommendations(recommendations)

    def _summary(
        self,
        metrics: dict[str, dict[str, Any]],
        directional_patterns: dict[str, dict[str, Any]],
    ) -> None:
        self._section_heading(self.content, "Performance at a glance")
        primary = (
            ("18-hole-equivalent score", "score_18_hole_equivalent"),
            ("Putts per hole", "putts_per_hole"),
            ("Fairway accuracy", "fairway_accuracy_pct"),
            ("Greens in regulation", "gir_pct"),
        )
        primary_grid = ctk.CTkFrame(self.content, fg_color="transparent")
        primary_grid.pack(fill="x", pady=(0, SPACE["md"]))
        for column in range(2):
            primary_grid.grid_columnconfigure(column, weight=1, uniform="analysis_kpi")
        for index, (label, key) in enumerate(primary):
            self._kpi_card(
                primary_grid,
                label,
                metrics.get(key, {}),
                row=index // 2,
                column=index % 2,
            )

        self._section_heading(self.content, "By category")
        category_grid = ctk.CTkFrame(self.content, fg_color="transparent")
        category_grid.pack(fill="x", pady=(0, SPACE["md"]))
        for column in range(2):
            category_grid.grid_columnconfigure(column, weight=1, uniform="analysis_categories")
        for index, (title, items) in enumerate(ANALYSIS_CATEGORY_METRICS):
            self._metric_group(
                category_grid,
                title,
                items,
                metrics,
                row=index // 2,
                column=index % 2,
            )
        self._directional_panel(directional_patterns)

    def _section_heading(self, parent, title: str) -> None:
        ctk.CTkLabel(
            parent,
            text=title,
            text_color=COLORS["forest"],
            font=font(FONT_SIZES["section_title"], "bold"),
            anchor="w",
        ).pack(fill="x", padx=SPACE["xs"], pady=(SPACE["sm"], SPACE["sm"]))

    def _card(self, parent, *, row: int, column: int) -> ctk.CTkFrame:
        card = ctk.CTkFrame(
            parent,
            fg_color=COLORS["white"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=CORNER_RADIUS["card"],
        )
        card.grid(row=row, column=column, sticky="nsew", padx=5, pady=5)
        return card

    def _kpi_card(
        self,
        parent,
        label: str,
        metric: dict[str, Any],
        *,
        row: int,
        column: int,
    ) -> None:
        card = self._card(parent, row=row, column=column)
        ctk.CTkLabel(
            card,
            text=label.upper(),
            text_color=COLORS["muted"],
            font=font(FONT_SIZES["caption"], "bold"),
            anchor="w",
        ).pack(fill="x", padx=SPACE["md"], pady=(SPACE["md"], SPACE["xs"]))
        numeric_value = metric.get("value")
        ctk.CTkLabel(
            card,
            text="N/A" if numeric_value is None else f"{numeric_value:,.1f}",
            text_color=COLORS["forest"],
            font=font(FONT_SIZES["kpi"], "bold"),
            anchor="w",
        ).pack(fill="x", padx=SPACE["md"], pady=(0, SPACE["xs"]))
        ctk.CTkLabel(
            card,
            text="" if numeric_value is None else metric.get("unit", ""),
            text_color=COLORS["charcoal"],
            font=font(FONT_SIZES["caption"]),
            anchor="w",
        ).pack(fill="x", padx=SPACE["md"], pady=(0, SPACE["xs"]))
        ctk.CTkLabel(
            card,
            text=f"{metric.get('sample_size', 0):,} {metric.get('sample_unit', 'observations')}",
            text_color=COLORS["muted"],
            font=font(FONT_SIZES["caption"]),
            anchor="w",
        ).pack(fill="x", padx=SPACE["md"], pady=(0, SPACE["md"]))
        if metric.get("unit") == "%" and metric.get("value") is not None:
            bar = ctk.CTkProgressBar(
                card,
                height=8,
                progress_color=COLORS["fairway"],
                fg_color=COLORS["sage"],
            )
            bar.pack(fill="x", padx=SPACE["md"], pady=(0, SPACE["md"]))
            bar.set(max(0.0, min(1.0, metric["value"] / 100)))

    def _metric_group(
        self,
        parent,
        title: str,
        items: tuple[tuple[str, str], ...],
        metrics: dict[str, dict[str, Any]],
        *,
        row: int,
        column: int,
    ) -> None:
        card = self._card(parent, row=row, column=column)
        ctk.CTkLabel(
            card,
            text=title,
            text_color=COLORS["forest"],
            font=font(FONT_SIZES["card_title"], "bold"),
            anchor="w",
        ).pack(fill="x", padx=SPACE["md"], pady=(SPACE["md"], SPACE["xs"]))
        for label, key in items:
            metric = metrics.get(key, {})
            value = self._format_metric(metric.get("value"), metric.get("unit", ""))
            sample = f"{metric.get('sample_size', 0):,} {metric.get('sample_unit', 'observations')}"
            row_frame = ctk.CTkFrame(card, fg_color="transparent")
            row_frame.pack(fill="x", padx=SPACE["md"], pady=SPACE["xs"])
            ctk.CTkLabel(
                row_frame,
                text=label,
                text_color=COLORS["charcoal"],
                anchor="w",
                justify="left",
                wraplength=220,
                font=font(FONT_SIZES["caption"]),
            ).pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(
                row_frame,
                text=value,
                text_color=COLORS["forest"],
                anchor="e",
                font=font(FONT_SIZES["body"], "bold"),
            ).pack(side="right", padx=(SPACE["xs"], 0))
            ctk.CTkLabel(
                card,
                text=f"Sample: {sample}",
                text_color=COLORS["muted"],
                anchor="w",
                font=font(FONT_SIZES["caption"]),
            ).pack(fill="x", padx=SPACE["md"], pady=(0, SPACE["xs"]))
            if metric.get("unit") == "%" and metric.get("value") is not None:
                bar = ctk.CTkProgressBar(
                    card,
                    height=7,
                    progress_color=COLORS["gold"] if key == "three_putt_pct" else COLORS["fairway"],
                    fg_color=COLORS["sage"],
                )
                bar.pack(fill="x", padx=SPACE["md"], pady=(0, SPACE["xs"]))
                bar.set(max(0.0, min(1.0, metric["value"] / 100)))
        ctk.CTkLabel(card, text="", height=SPACE["xs"]).pack()

    def _directional_panel(self, patterns: dict[str, dict[str, Any]]) -> None:
        self._section_heading(self.content, "Directional patterns")
        card = ctk.CTkFrame(
            self.content,
            fg_color=COLORS["white"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=CORNER_RADIUS["card"],
        )
        card.pack(fill="x", padx=5, pady=5)
        for key in ("fairway_misses", "green_misses"):
            pattern = patterns[key]
            ctk.CTkLabel(
                card,
                text=pattern["name"],
                text_color=COLORS["forest"],
                font=font(FONT_SIZES["card_title"], "bold"),
                anchor="w",
            ).pack(fill="x", padx=SPACE["md"], pady=(SPACE["md"], SPACE["xs"]))
            ctk.CTkLabel(
                card,
                text=(
                    f"{pattern['message']} · {pattern['sample_size']:,} "
                    f"{pattern['sample_unit']} from {pattern['complete_rounds']} complete rounds"
                ),
                text_color=COLORS["muted"],
                anchor="w",
                justify="left",
                wraplength=820,
                font=font(FONT_SIZES["caption"]),
            ).pack(fill="x", padx=SPACE["md"], pady=(0, SPACE["xs"]))
            for direction, percentage in pattern["percentages"].items():
                row = ctk.CTkFrame(card, fg_color="transparent")
                row.pack(fill="x", padx=SPACE["md"], pady=2)
                ctk.CTkLabel(
                    row,
                    text=direction.title(),
                    text_color=COLORS["charcoal"],
                    width=90,
                    anchor="w",
                    font=font(FONT_SIZES["caption"]),
                ).pack(side="left")
                count = pattern["counts"][direction]
                ctk.CTkLabel(
                    row,
                    text=f"{count:,} misses" if pattern["complete_rounds"] else "N/A",
                    text_color=COLORS["muted"],
                    width=82,
                    anchor="e",
                    font=font(FONT_SIZES["caption"]),
                ).pack(side="right", padx=(SPACE["xs"], 0))
                if percentage is not None:
                    bar = ctk.CTkProgressBar(
                        row,
                        height=8,
                        progress_color=COLORS["fairway"] if direction == pattern["dominant_direction"] else COLORS["gold"],
                        fg_color=COLORS["sage"],
                    )
                    bar.pack(side="left", fill="x", expand=True, padx=SPACE["sm"])
                    bar.set(percentage / 100)
                ctk.CTkLabel(
                    row,
                    text="N/A" if percentage is None else f"{percentage:.1f}%",
                    text_color=COLORS["muted"],
                    width=56,
                    anchor="e",
                    font=font(FONT_SIZES["caption"]),
                ).pack(side="right", padx=(SPACE["xs"], 0))

    @staticmethod
    def _format_metric(value: Any, unit: str) -> str:
        if value is None:
            return "N/A"
        if unit == "%":
            return f"{value:.1f}%"
        if unit in ("yd", "ft"):
            return f"{value:.1f} {unit}"
        return f"{value:.1f} {unit}" if isinstance(value, float) else f"{value} {unit}".strip()

    @staticmethod
    def _draw_line_chart(canvas: tk.Canvas, chart: dict[str, Any]) -> None:
        draw_time_series_chart(
            canvas,
            chart["observations"],
            chart["unit"],
        )

    @staticmethod
    def _draw_club_chart(canvas: tk.Canvas, chart: dict[str, Any]) -> None:
        canvas.delete("all")
        clubs = chart["clubs"]
        width = canvas.winfo_width()
        height = canvas.winfo_height()
        width = width if width > 1 else 320
        height = height if height > 1 else 210
        label_width = 88
        plot_left = label_width + 8
        value_width = 78
        plot_right = width - value_width - 10
        top, bottom = 34, height - 30
        values = [
            distance
            for club in clubs
            for distance in (club.get("average_distance_yd"), club.get("longest_distance_yd"))
            if distance is not None
        ]
        if not values:
            canvas.create_text(
                width / 2,
                height / 2,
                text="No club distances recorded",
                fill=COLORS["muted"],
            )
            return
        maximum = max(values) or 1
        for index in range(5):
            position = plot_left + index * (plot_right - plot_left) / 4
            tick = maximum * index / 4
            canvas.create_line(
                position,
                top,
                position,
                bottom,
                fill=COLORS["sage"],
                width=1,
            )
            canvas.create_text(
                position,
                top - 8,
                text=f"{tick:.1f} yd",
                anchor="s",
                fill=COLORS["muted"],
                font=("Avenir Next", 9),
            )
        row_height = (bottom - top) / max(len(clubs), 1)
        for index, club in enumerate(clubs):
            y = top + index * row_height + row_height / 2
            canvas.create_text(label_width - 6, y, text=club["club_name"], anchor="e", fill=COLORS["charcoal"])
            for offset, key, color in (
                (-5, "average_distance_yd", COLORS["fairway"]),
                (5, "longest_distance_yd", COLORS["gold"]),
            ):
                value = club.get(key)
                if value is None:
                    continue
                x_end = plot_left + value / maximum * (plot_right - plot_left)
                canvas.create_line(
                    plot_left,
                    y + offset,
                    x_end,
                    y + offset,
                    fill=color,
                    width=4,
                )
                canvas.create_text(
                    width - 6,
                    y + offset,
                    text=f"{value:.1f} yd",
                    anchor="e",
                    fill=COLORS["charcoal"],
                    font=("Avenir Next", 9),
                )
        canvas.create_text(
            label_width,
            height - 8,
            text="Average",
            anchor="w",
            fill=COLORS["fairway"],
        )
        canvas.create_text(
            label_width + 95,
            height - 8,
            text="Longest",
            anchor="w",
            fill=COLORS["warning"],
        )

    def _trend_table(self, trends: dict[str, dict[str, Any]]) -> None:
        card = ctk.CTkFrame(
            self.content,
            fg_color=COLORS["white"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=CORNER_RADIUS["card"],
        )
        card.pack(fill="x", padx=5, pady=6)
        ctk.CTkLabel(
            card,
            text="Recent versus previous trends",
            text_color=COLORS["forest"],
            font=font(FONT_SIZES["card_title"], "bold"),
        ).pack(
            anchor="w", padx=SPACE["md"], pady=(SPACE["md"], SPACE["xs"])
        )
        ctk.CTkLabel(
            card,
            text="Each metric uses its own unit and compares up to five recent valid observations with the preceding five. Direction alone does not indicate cause or rank performance.",
            text_color=COLORS["muted"],
            anchor="w",
            justify="left",
            wraplength=850,
            font=font(FONT_SIZES["caption"]),
        ).pack(anchor="w", padx=SPACE["md"], pady=(0, SPACE["sm"]))
        for key, label in self.TREND_LABELS.items():
            trend = trends[key]
            direction = trend["direction"].replace("_", " ").title()
            if trend["direction"] == "insufficient_data":
                comparison = f"{direction} · recent {trend['recent_observations']} observations, previous {trend['previous_observations']} observations"
                trend_color = COLORS["muted"]
            else:
                if trend["direction"] == "stable":
                    trend_state = "Stable"
                    trend_color = COLORS["muted"]
                elif trend["direction"] == self.TREND_BETTER_DIRECTION[key]:
                    trend_state = "Improving"
                    trend_color = COLORS["fairway"]
                else:
                    trend_state = "Declining"
                    trend_color = COLORS["warning"]
                comparison = (
                    f"Recent {trend['recent_mean']:.1f} {trend['unit']} "
                    f"(n={trend['recent_observations']}) · previous {trend['previous_mean']:.1f} {trend['unit']} "
                    f"(n={trend['previous_observations']}) · {trend_state}"
                )
            ctk.CTkLabel(
                card,
                text=f"{label}: {comparison}",
                text_color=trend_color,
                anchor="w",
                justify="left",
                font=font(FONT_SIZES["caption"]),
            ).pack(
                fill="x", padx=SPACE["lg"], pady=3
            )

    def _round_comparisons(self, comparisons: list[dict[str, Any]]) -> None:
        card = ctk.CTkFrame(
            self.content,
            fg_color=COLORS["white"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=CORNER_RADIUS["card"],
        )
        card.pack(fill="x", padx=5, pady=6)
        ctk.CTkLabel(
            card,
            text="Historical round comparisons",
            text_color=COLORS["forest"],
            font=font(FONT_SIZES["card_title"], "bold"),
        ).pack(
            anchor="w", padx=SPACE["md"], pady=(SPACE["md"], SPACE["xs"])
        )
        ctk.CTkLabel(
            card,
            text="Each round is shown with its own recorded measures. Blank statistics remain unavailable.",
            text_color=COLORS["muted"],
            anchor="w",
            font=font(FONT_SIZES["caption"]),
        ).pack(anchor="w", padx=SPACE["md"], pady=(0, SPACE["sm"]))
        for comparison in comparisons:
            round_record = comparison["round"]
            course = f" · {round_record['course_name']}" if round_record.get("course_name") else ""
            title = (
                f"{format_round_date(round_record['round_date'])} · {round_record['holes_played']} holes · "
                f"{round_record['gross_score']} strokes{course}"
            )
            ctk.CTkLabel(
                card,
                text=title,
                text_color=COLORS["forest"],
                font=font(FONT_SIZES["caption"], "bold"),
                anchor="w",
            ).pack(
                fill="x", padx=SPACE["lg"], pady=(SPACE["sm"], 2)
            )
            labels = (
                ("Score per hole", "score_per_hole"),
                ("Putts per hole", "putts_per_hole"),
                ("Driving distance", "driving_average_yd"),
                ("Fairway accuracy", "fairway_accuracy_pct"),
                ("GIR", "gir_pct"),
                ("Penalty strokes per hole", "penalties_per_hole"),
            )
            details = "   ·   ".join(
                f"{label}: {self._observation_text(comparison[key])}"
                for label, key in labels
            )
            ctk.CTkLabel(
                card,
                text=details,
                text_color=COLORS["charcoal"],
                anchor="w",
                justify="left",
                wraplength=880,
                font=font(FONT_SIZES["caption"]),
            ).pack(
                fill="x", padx=SPACE["xl"], pady=(0, SPACE["xs"])
            )

    @staticmethod
    def _observation_text(observation: dict[str, Any] | None) -> str:
        if observation is None:
            return "N/A"
        value = observation["value"]
        unit = observation["unit"]
        if unit == "%":
            return f"{value:.1f}%"
        if unit == "yd":
            return f"{value:.1f} yd"
        return f"{value:.1f} {unit}"

    def _recommendations(self, result: dict[str, Any]) -> None:
        card = ctk.CTkFrame(
            self.content,
            fg_color=COLORS["white"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=CORNER_RADIUS["card"],
        )
        card.pack(fill="x", padx=5, pady=6)
        ctk.CTkLabel(
            card,
            text="Improvement recommendations",
            text_color=COLORS["forest"],
            font=font(FONT_SIZES["card_title"], "bold"),
        ).pack(
            anchor="w", padx=SPACE["md"], pady=(SPACE["md"], SPACE["xs"])
        )
        for evaluation in result["evaluations"].values():
            ctk.CTkLabel(
                card,
                text=(
                    f"{evaluation['label']}: {evaluation['message']} · "
                    f"{evaluation['value_display']} (threshold {evaluation['threshold_display']}; "
                    f"{evaluation['sample_size']} {evaluation['sample_unit']})"
                ),
                text_color=COLORS["charcoal"],
                anchor="w", justify="left", wraplength=850,
                font=font(FONT_SIZES["caption"]),
            ).pack(fill="x", padx=SPACE["md"], pady=3)
            practice = evaluation["practice_recommendation"]
            if practice:
                ctk.CTkLabel(
                    card,
                    text=practice,
                    text_color=COLORS["forest"],
                    anchor="w",
                    justify="left",
                    wraplength=820,
                    font=font(FONT_SIZES["caption"], "bold"),
                ).pack(
                    fill="x", padx=SPACE["lg"], pady=(0, SPACE["xs"])
                )
        ctk.CTkLabel(
            card,
            text="Recommendations use recorded values and minimum samples; categories are not ranked.",
            text_color=COLORS["muted"],
            anchor="w", wraplength=850,
            font=font(FONT_SIZES["caption"]),
        ).pack(fill="x", padx=SPACE["md"], pady=(SPACE["sm"], SPACE["md"]))
