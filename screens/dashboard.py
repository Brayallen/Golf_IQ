"""Premium, glanceable Home dashboard using shared calculation results."""

from __future__ import annotations

from typing import Any

import customtkinter as ctk

from database import Database
from screens.theme import COLORS, CORNER_RADIUS, FONT_SIZES, SPACE, font
from .dashboard_data import build_dashboard_view, format_metric, sample_text


PRIMARY_METRICS = (
    ("18-hole-equivalent score", "score_18_hole_equivalent", False),
    ("Average score · 9 holes", "score_9_hole", False),
    ("Average score · 18 holes", "score_18_hole", False),
    ("Putts per hole", "putts_per_hole", False),
)

CATEGORY_METRICS = (
    (
        "Putting",
        (
            ("Average putts · 9-hole rounds", "putts_per_9_hole_round", False),
            ("Average putts · 18-hole rounds", "putts_per_18_hole_round", False),
            ("Three-or-more-putt rate", "three_putt_pct", False),
            ("Three-or-more-putt holes", "three_plus_putt_holes", True),
        ),
    ),
    (
        "Driving",
        (
            ("Weighted driving average", "driving_average_yd", False),
            ("Fairway accuracy", "fairway_accuracy_pct", False),
        ),
    ),
    (
        "Approach",
        (("Greens in regulation", "gir_pct", False),),
    ),
    (
        "Short Game",
        (
            ("Up-and-down success", "up_and_down_pct", False),
            ("Successful up-and-downs", "up_and_down_successes", True),
            ("Up-and-down attempts", "up_and_down_attempts", True),
            ("Sand-save success", "sand_save_pct", False),
            ("Successful sand saves", "sand_saves", True),
            ("Bunker visits", "bunker_visits", True),
        ),
    ),
    (
        "Penalties",
        (
            ("Average penalties · 9-hole rounds", "penalties_per_9_hole_round", False),
            ("Average penalties · 18-hole rounds", "penalties_per_18_hole_round", False),
            ("Penalties · 18-hole equivalent", "penalties_18_hole_equivalent", False),
            ("Recorded penalty strokes", "penalty_strokes", True),
        ),
    ),
)


class DashboardScreen(ctk.CTkFrame):
    """Summary dashboard; aggregate formulas remain in calculations.statistics."""

    def __init__(self, master, database: Database):
        super().__init__(master, fg_color=COLORS["ivory"])
        self.database = database

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=SPACE["xl"], pady=(SPACE["xl"], SPACE["md"]))
        ctk.CTkLabel(
            header,
            text="Your game at a glance",
            text_color=COLORS["forest"],
            font=font(FONT_SIZES["page_title"], "bold"),
        ).pack(side="left", anchor="w")
        ctk.CTkButton(
            header,
            text="Refresh",
            width=92,
            height=36,
            command=self.refresh,
            fg_color=COLORS["forest"],
            hover_color=COLORS["fairway"],
            text_color=COLORS["white"],
            corner_radius=CORNER_RADIUS["control"],
            font=font(FONT_SIZES["body"], "bold"),
        ).pack(side="right")

        self.content = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            scrollbar_button_color=COLORS["fairway"],
            scrollbar_button_hover_color=COLORS["forest"],
        )
        self.content.pack(fill="both", expand=True, padx=SPACE["lg"], pady=(0, SPACE["md"]))
        self.refresh()

    def refresh(self) -> None:
        """Reload records so saved, edited, and deleted rounds are reflected."""
        for child in self.content.winfo_children():
            child.destroy()
        view = build_dashboard_view(self.database.list_rounds())
        if view["is_empty"]:
            self._empty_state(view["recommendations"])
            return

        self._section_heading(self.content, "At a glance", "A concise read on your recent scoring and putting.")
        kpi_grid = ctk.CTkFrame(self.content, fg_color="transparent")
        kpi_grid.pack(fill="x", pady=(0, SPACE["md"]))
        for column in range(2):
            kpi_grid.grid_columnconfigure(column, weight=1, uniform="dashboard_kpis")
        for index, (label, key, count) in enumerate(PRIMARY_METRICS):
            self._kpi_card(
                kpi_grid,
                label,
                view["metrics"][key],
                count=count,
                row=index // 2,
                column=index % 2,
            )

        self._section_heading(self.content, "Performance by category")
        category_grid = ctk.CTkFrame(self.content, fg_color="transparent")
        category_grid.pack(fill="x", pady=(0, SPACE["md"]))
        for column in range(2):
            category_grid.grid_columnconfigure(column, weight=1, uniform="dashboard_categories")
        category_patterns = {
            "Driving": view["directional_patterns"]["fairway_misses"],
            "Approach": view["directional_patterns"]["green_misses"],
        }
        for index, (title, metric_specs) in enumerate(CATEGORY_METRICS):
            pattern = category_patterns.get(title)
            self._category_card(
                category_grid,
                title,
                metric_specs,
                view["metrics"],
                pattern,
                row=index // 2,
                column=index % 2,
            )

        self._recent_rounds(view["recent_rounds"])
        self._recommendation_panel(view["recommendations"])

    def _section_heading(self, parent, title: str, subtitle: str | None = None) -> None:
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill="x", padx=SPACE["xs"], pady=(SPACE["sm"], SPACE["sm"]))
        ctk.CTkLabel(
            frame,
            text=title,
            text_color=COLORS["forest"],
            font=font(FONT_SIZES["section_title"], "bold"),
            anchor="w",
        ).pack(anchor="w")
        if subtitle:
            ctk.CTkLabel(
                frame,
                text=subtitle,
                text_color=COLORS["muted"],
                font=font(FONT_SIZES["body"]),
                anchor="w",
            ).pack(anchor="w", pady=(2, 0))

    def _card(self, parent, *, row: int, column: int) -> ctk.CTkFrame:
        card = ctk.CTkFrame(
            parent,
            fg_color=COLORS["white"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=CORNER_RADIUS["card"],
        )
        card.grid(row=row, column=column, sticky="nsew", padx=6, pady=6)
        return card

    def _kpi_card(
        self,
        parent,
        label: str,
        metric: dict[str, Any],
        *,
        count: bool,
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
        ).pack(fill="x", padx=SPACE["lg"], pady=(SPACE["md"], SPACE["xs"]))
        ctk.CTkLabel(
            card,
            text=format_metric(metric, count=count),
            text_color=COLORS["forest"],
            font=font(FONT_SIZES["kpi"], "bold"),
            anchor="w",
        ).pack(fill="x", padx=SPACE["lg"], pady=(0, SPACE["xs"]))
        ctk.CTkLabel(
            card,
            text=sample_text(metric),
            text_color=COLORS["muted"],
            font=font(FONT_SIZES["caption"]),
            anchor="w",
        ).pack(fill="x", padx=SPACE["lg"], pady=(0, SPACE["md"]))

    def _category_card(
        self,
        parent,
        title: str,
        metric_specs: tuple[tuple[str, str, bool], ...],
        metrics: dict[str, dict[str, Any]],
        pattern: dict[str, Any] | None,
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
        for label, key, count in metric_specs:
            self._metric_row(card, label, metrics[key], count=count)
        if pattern is not None:
            ctk.CTkLabel(
                card,
                text=f"{pattern['message']} · {pattern['sample_size']:,} {pattern['sample_unit']}",
                text_color=COLORS["muted"],
                font=font(FONT_SIZES["caption"]),
                anchor="w",
                justify="left",
                wraplength=420,
            ).pack(fill="x", padx=SPACE["md"], pady=(SPACE["xs"], SPACE["md"]))
        else:
            ctk.CTkLabel(card, text="", height=SPACE["sm"]).pack()

    @staticmethod
    def _metric_row(parent, label: str, metric: dict[str, Any], *, count: bool = False) -> None:
        value = format_metric(metric, count=count)
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=SPACE["md"], pady=SPACE["xs"])
        row.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            row,
            text=label,
            text_color=COLORS["charcoal"],
            anchor="w",
            justify="left",
            wraplength=260,
            font=font(FONT_SIZES["body"]),
        ).grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(
            row,
            text=value,
            text_color=COLORS["forest"],
            anchor="e",
            font=font(FONT_SIZES["body"], "bold"),
        ).grid(row=0, column=1, sticky="e", padx=(SPACE["sm"], 0))
        ctk.CTkLabel(
            row,
            text=sample_text(metric),
            text_color=COLORS["muted"],
            anchor="w",
            font=font(FONT_SIZES["caption"]),
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 2))

    def _empty_state(self, recommendations: dict[str, Any]) -> None:
        card = ctk.CTkFrame(
            self.content,
            fg_color=COLORS["white"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=CORNER_RADIUS["card"],
        )
        card.pack(fill="x", padx=6, pady=SPACE["lg"])
        ctk.CTkLabel(
            card,
            text="A fresh start",
            text_color=COLORS["forest"],
            font=font(FONT_SIZES["section_title"], "bold"),
        ).pack(anchor="w", padx=SPACE["xl"], pady=(SPACE["xl"], SPACE["xs"]))
        ctk.CTkLabel(
            card,
            text="Enter a round to see your scoring, putting, driving, accuracy, and short-game summaries.",
            text_color=COLORS["muted"],
            anchor="w",
            justify="left",
            wraplength=680,
            font=font(FONT_SIZES["body"]),
        ).pack(fill="x", padx=SPACE["xl"], pady=(0, SPACE["lg"]))
        self._recommendation_panel(recommendations)

    def _recent_rounds(self, rounds: list[dict[str, Any]]) -> None:
        self._section_heading(self.content, "Recent rounds")
        card = ctk.CTkFrame(
            self.content,
            fg_color=COLORS["white"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=CORNER_RADIUS["card"],
        )
        card.pack(fill="x", padx=6, pady=(0, SPACE["md"]))
        for round_record in rounds:
            course = f" · {round_record['course_name']}" if round_record.get("course_name") else ""
            row = ctk.CTkFrame(card, fg_color=COLORS["white"])
            row.pack(fill="x", padx=SPACE["md"], pady=SPACE["xs"])
            ctk.CTkLabel(
                row,
                text=round_record["round_date"],
                text_color=COLORS["forest"],
                font=font(FONT_SIZES["body"], "bold"),
                width=100,
                anchor="w",
            ).pack(side="left", padx=(SPACE["xs"], SPACE["md"]), pady=SPACE["sm"])
            ctk.CTkLabel(
                row,
                text=f"{round_record['holes_played']} holes · {round_record['gross_score']} strokes{course}",
                text_color=COLORS["charcoal"],
                anchor="w",
                justify="left",
            ).pack(side="left", fill="x", expand=True, pady=SPACE["sm"])

    def _recommendation_panel(self, recommendations: dict[str, Any]) -> None:
        self._section_heading(self.content, "Practice focus", "Threshold-based suggestions, shown without ranking categories.")
        card = ctk.CTkFrame(
            self.content,
            fg_color=COLORS["white"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=CORNER_RADIUS["card"],
        )
        card.pack(fill="x", padx=6, pady=(0, SPACE["xl"]))
        triggered = recommendations["recommendations"]
        if not triggered:
            evaluations = recommendations["evaluations"].values()
            message = (
                "Not enough data yet for some recommendation thresholds."
                if any(item["recommendation_status"] == "insufficient_data" for item in evaluations)
                else "No recommendations triggered by the recorded metrics."
            )
            ctk.CTkLabel(
                card,
                text=message,
                text_color=COLORS["muted"],
                anchor="w",
                font=font(FONT_SIZES["body"]),
            ).pack(anchor="w", padx=SPACE["lg"], pady=SPACE["lg"])
            return

        for item in triggered:
            recommendation = ctk.CTkFrame(
                card,
                fg_color=COLORS["sage"],
                corner_radius=CORNER_RADIUS["control"],
            )
            recommendation.pack(fill="x", padx=SPACE["md"], pady=SPACE["xs"])
            ctk.CTkLabel(
                recommendation,
                text=item["label"],
                text_color=COLORS["forest"],
                font=font(FONT_SIZES["body"], "bold"),
                anchor="w",
            ).pack(fill="x", padx=SPACE["md"], pady=(SPACE["sm"], 2))
            ctk.CTkLabel(
                recommendation,
                text=(
                    f"{item['value_display']} · threshold {item['threshold_display']} · "
                    f"sample {item['sample_size']:,} {item['sample_unit']}"
                ),
                text_color=COLORS["charcoal"],
                anchor="w",
                justify="left",
                wraplength=720,
            ).pack(fill="x", padx=SPACE["md"], pady=2)
            ctk.CTkLabel(
                recommendation,
                text=item["practice_recommendation"],
                text_color=COLORS["charcoal"],
                anchor="w",
                justify="left",
                wraplength=720,
            ).pack(fill="x", padx=SPACE["md"], pady=(2, SPACE["sm"]))
