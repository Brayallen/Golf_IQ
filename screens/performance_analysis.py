"""Historical charts and comparisons using the shared calculation API."""

from __future__ import annotations

import tkinter as tk
from typing import Any

import customtkinter as ctk

from calculations.recommendations import generate_recommendations
from calculations.statistics import calculate_statistics
from database import Database
from .performance_analysis_data import build_analysis_view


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

    def __init__(self, master, database: Database):
        super().__init__(master, fg_color="transparent")
        self.database = database
        self._chart_canvases: list[tuple[tk.Canvas, dict[str, Any]]] = []

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(20, 8))
        ctk.CTkLabel(
            header,
            text="Performance Analysis",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).pack(side="left", anchor="w")
        ctk.CTkButton(header, text="Refresh", width=90, command=self.refresh).pack(side="right")
        self.content = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.content.pack(fill="both", expand=True, padx=14, pady=(0, 12))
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
                justify="left",
                anchor="w",
                wraplength=720,
                font=ctk.CTkFont(size=16),
            ).pack(fill="x", padx=12, pady=24)
            self._recommendations(recommendations)
            return

        self._summary(view["metrics"])
        charts = list(view["charts"].values())
        if view["club_distances"]:
            charts.append({"title": "Club distance comparison", "unit": "yd", "clubs": view["club_distances"]})
        chart_grid = ctk.CTkFrame(self.content, fg_color="transparent")
        chart_grid.pack(fill="x", padx=2, pady=2)
        chart_grid.grid_columnconfigure(0, weight=1, uniform="analysis_chart")
        chart_grid.grid_columnconfigure(1, weight=1, uniform="analysis_chart")
        for index, chart_data in enumerate(charts):
            card = ctk.CTkFrame(chart_grid, corner_radius=12)
            card.grid(row=index // 2, column=index % 2, sticky="nsew", padx=5, pady=5)
            ctk.CTkLabel(
                card,
                text=chart_data["title"],
                font=ctk.CTkFont(size=16, weight="bold"),
            ).pack(anchor="w", padx=12, pady=(10, 2))
            canvas = tk.Canvas(card, height=205, background="#242424", highlightthickness=0)
            canvas.pack(fill="x", expand=True, padx=6, pady=(2, 8))
            if "clubs" in chart_data:
                canvas.bind("<Configure>", lambda event, c=canvas, data=chart_data: self._draw_club_chart(c, data))
                self._chart_canvases.append((canvas, chart_data))
                self._draw_club_chart(canvas, chart_data)
            else:
                canvas.bind("<Configure>", lambda event, c=canvas, data=chart_data: self._draw_line_chart(c, data))
                self._chart_canvases.append((canvas, chart_data))
                self._draw_line_chart(canvas, chart_data)

        self._trend_table(view["trends"])
        self._round_comparisons(view["comparisons"])
        self._recommendations(recommendations)

    def _summary(self, metrics: dict[str, dict[str, Any]]) -> None:
        card = ctk.CTkFrame(self.content, corner_radius=12)
        card.pack(fill="x", padx=5, pady=6)
        ctk.CTkLabel(card, text="Recorded performance", font=ctk.CTkFont(size=17, weight="bold")).pack(
            anchor="w", padx=14, pady=(12, 4)
        )
        labels = (
            ("Average score, 9 holes", "score_9_hole"),
            ("Average score, 18 holes", "score_18_hole"),
            ("18-hole-equivalent score", "score_18_hole_equivalent"),
            ("Putts per 9-hole round", "putts_per_9_hole_round"),
            ("Putts per 18-hole round", "putts_per_18_hole_round"),
            ("Putts per hole", "putts_per_hole"),
            ("Weighted driving average", "driving_average_yd"),
            ("Fairway accuracy", "fairway_accuracy_pct"),
            ("Greens in regulation", "gir_pct"),
            ("Three-or-more-putt holes", "three_putt_pct"),
            ("Penalty strokes per 9-hole round", "penalties_per_9_hole_round"),
            ("Penalty strokes per 18-hole round", "penalties_per_18_hole_round"),
            ("Penalties per 18-hole equivalent", "penalties_18_hole_equivalent"),
            ("Up-and-down success", "up_and_down_pct"),
            ("Sand-save success", "sand_save_pct"),
        )
        for label, key in labels:
            metric = metrics.get(key, {})
            value = metric.get("value")
            unit = metric.get("unit", "")
            display = self._format_metric(value, unit)
            sample_size = metric.get("sample_size", 0)
            sample_unit = metric.get("sample_unit", "observations")
            ctk.CTkLabel(
                card,
                text=f"{label}: {display} · {sample_size} {sample_unit}",
                anchor="w",
            ).pack(fill="x", padx=18, pady=2)
        ctk.CTkLabel(
            card,
            text="Stroke-reduction opportunities are descriptive and do not establish what caused a score to change.",
            anchor="w", justify="left", wraplength=850,
        ).pack(fill="x", padx=14, pady=(5, 12))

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
        canvas.delete("all")
        observations = chart["observations"]
        width = max(canvas.winfo_width(), 300)
        height = max(canvas.winfo_height(), 180)
        left, right, top, bottom = 58, width - 20, 24, height - 34
        canvas.create_text(left, 11, text=chart["unit"], anchor="w", fill="#dddddd")
        if not observations:
            canvas.create_text(width / 2, height / 2, text="Not enough recorded data", fill="#bbbbbb")
            return

        values = [item["value"] for item in observations]
        low, high = min(values), max(values)
        if high == low:
            padding = max(abs(high) * 0.05, 0.5)
            low, high = low - padding, high + padding
        else:
            padding = (high - low) * 0.12
            low, high = low - padding, high + padding
        canvas.create_line(left, top, left, bottom, fill="#777777")
        canvas.create_line(left, bottom, right, bottom, fill="#777777")
        canvas.create_text(left - 7, top, text=f"{max(values):.1f}", anchor="e", fill="#cccccc")
        canvas.create_text(left - 7, bottom, text=f"{min(values):.1f}", anchor="e", fill="#cccccc")
        points = []
        for index, value in enumerate(values):
            x = left if len(values) == 1 else left + index * (right - left) / (len(values) - 1)
            y = bottom - (value - low) * (bottom - top) / (high - low)
            points.append((x, y))
        if len(points) >= 2:
            canvas.create_line(*[coordinate for point in points for coordinate in point], fill="#55b89f", width=2)
        for x, y in points:
            canvas.create_oval(x - 3, y - 3, x + 3, y + 3, fill="#8dd7c4", outline="")
        first_date, last_date = observations[0]["round_date"], observations[-1]["round_date"]
        canvas.create_text(left, height - 10, text=first_date, anchor="w", fill="#cccccc")
        if last_date != first_date:
            canvas.create_text(right, height - 10, text=last_date, anchor="e", fill="#cccccc")

    @staticmethod
    def _draw_club_chart(canvas: tk.Canvas, chart: dict[str, Any]) -> None:
        canvas.delete("all")
        clubs = chart["clubs"]
        width = max(canvas.winfo_width(), 300)
        height = max(canvas.winfo_height(), 180)
        label_width, right, top = 84, width - 50, 16
        values = [
            distance
            for club in clubs
            for distance in (club.get("average_distance_yd"), club.get("longest_distance_yd"))
            if distance is not None
        ]
        if not values:
            canvas.create_text(width / 2, height / 2, text="No club distances recorded", fill="#bbbbbb")
            return
        maximum = max(values) or 1
        canvas.create_text(label_width, 9, text=f"0 yd", anchor="w", fill="#cccccc")
        canvas.create_text(right, 9, text=f"{maximum:.1f} yd", anchor="e", fill="#cccccc")
        row_height = max(28, (height - top - 18) / len(clubs))
        for index, club in enumerate(clubs):
            y = top + index * row_height + row_height / 2
            canvas.create_text(label_width - 6, y, text=club["club_name"], anchor="e", fill="#dddddd")
            for offset, key, color in ((-5, "average_distance_yd", "#55b89f"), (5, "longest_distance_yd", "#6f92d8")):
                value = club.get(key)
                if value is None:
                    continue
                x_end = label_width + value / maximum * (right - label_width)
                canvas.create_line(label_width, y + offset, x_end, y + offset, fill=color, width=5)
                canvas.create_text(min(x_end + 4, right), y + offset, text=f"{value:.1f} yd", anchor="w", fill="#dddddd")
        canvas.create_text(label_width, height - 8, text="Average", anchor="w", fill="#55b89f")
        canvas.create_text(label_width + 95, height - 8, text="Longest", anchor="w", fill="#6f92d8")

    def _trend_table(self, trends: dict[str, dict[str, Any]]) -> None:
        card = ctk.CTkFrame(self.content, corner_radius=12)
        card.pack(fill="x", padx=5, pady=6)
        ctk.CTkLabel(card, text="Recent versus previous trends", font=ctk.CTkFont(size=17, weight="bold")).pack(
            anchor="w", padx=14, pady=(12, 4)
        )
        ctk.CTkLabel(
            card,
            text="Each metric uses its own unit and compares up to five recent valid observations with the preceding five. Direction alone does not indicate cause or rank performance.",
            anchor="w",
            justify="left",
            wraplength=850,
        ).pack(anchor="w", padx=14, pady=(0, 6))
        for key, label in self.TREND_LABELS.items():
            trend = trends[key]
            direction = trend["direction"].replace("_", " ").title()
            if trend["direction"] == "insufficient_data":
                comparison = f"{direction} · recent {trend['recent_observations']} observations, previous {trend['previous_observations']} observations"
            else:
                comparison = (
                    f"Recent {trend['recent_mean']:.1f} {trend['unit']} "
                    f"(n={trend['recent_observations']}) · previous {trend['previous_mean']:.1f} {trend['unit']} "
                    f"(n={trend['previous_observations']}) · {direction}"
                )
            ctk.CTkLabel(card, text=f"{label}: {comparison}", anchor="w", justify="left").pack(
                fill="x", padx=18, pady=3
            )

    def _round_comparisons(self, comparisons: list[dict[str, Any]]) -> None:
        card = ctk.CTkFrame(self.content, corner_radius=12)
        card.pack(fill="x", padx=5, pady=6)
        ctk.CTkLabel(card, text="Historical round comparisons", font=ctk.CTkFont(size=17, weight="bold")).pack(
            anchor="w", padx=14, pady=(12, 4)
        )
        ctk.CTkLabel(
            card,
            text="Each round is shown with its own recorded measures. Blank statistics remain unavailable.",
            anchor="w",
        ).pack(anchor="w", padx=14, pady=(0, 6))
        for comparison in comparisons:
            round_record = comparison["round"]
            course = f" · {round_record['course_name']}" if round_record.get("course_name") else ""
            title = (
                f"{round_record['round_date']} · {round_record['holes_played']} holes · "
                f"{round_record['gross_score']} strokes{course}"
            )
            ctk.CTkLabel(card, text=title, font=ctk.CTkFont(weight="bold"), anchor="w").pack(
                fill="x", padx=16, pady=(8, 2)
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
            ctk.CTkLabel(card, text=details, anchor="w", justify="left", wraplength=880).pack(
                fill="x", padx=22, pady=(0, 5)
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
        card = ctk.CTkFrame(self.content, corner_radius=12)
        card.pack(fill="x", padx=5, pady=6)
        ctk.CTkLabel(card, text="Improvement recommendations", font=ctk.CTkFont(size=17, weight="bold")).pack(
            anchor="w", padx=14, pady=(12, 4)
        )
        for evaluation in result["evaluations"].values():
            ctk.CTkLabel(
                card,
                text=(
                    f"{evaluation['label']}: {evaluation['message']} · "
                    f"{evaluation['value_display']} (threshold {evaluation['threshold_display']}; "
                    f"{evaluation['sample_size']} {evaluation['sample_unit']})"
                ),
                anchor="w", justify="left", wraplength=850,
            ).pack(fill="x", padx=16, pady=3)
            practice = evaluation["practice_recommendation"]
            if practice:
                ctk.CTkLabel(card, text=practice, anchor="w", justify="left", wraplength=820).pack(
                    fill="x", padx=28, pady=(0, 5)
                )
        ctk.CTkLabel(
            card,
            text="Recommendations use recorded values and minimum samples; categories are not ranked.",
            anchor="w", wraplength=850,
        ).pack(fill="x", padx=14, pady=(6, 12))
