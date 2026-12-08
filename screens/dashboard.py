"""Home dashboard backed by fresh SQLite records and shared calculations."""

from __future__ import annotations

from typing import Any

import customtkinter as ctk

from database import Database
from .dashboard_data import build_dashboard_view, format_metric, sample_text


class DashboardScreen(ctk.CTkFrame):
    """Summary dashboard; all aggregate formulas live in calculations.statistics."""

    METRIC_CARDS = (
        ("Scoring", (
            ("Average score · 9 holes", "score_9_hole", False),
            ("Average score · 18 holes", "score_18_hole", False),
            ("18-hole-equivalent score", "score_18_hole_equivalent", False),
        )),
        ("Putting", (
            ("Average putts · 9-hole rounds", "putts_per_9_hole_round", False),
            ("Average putts · 18-hole rounds", "putts_per_18_hole_round", False),
            ("Putts per hole", "putts_per_hole", False),
            ("Three-or-more-putt holes", "three_plus_putt_holes", True),
            ("Three-or-more-putt rate", "three_putt_pct", False),
        )),
        ("Driving and accuracy", (
            ("Weighted driving average", "driving_average_yd", False),
            ("Fairway accuracy", "fairway_accuracy_pct", False),
            ("Greens in regulation", "gir_pct", False),
        )),
        ("Penalties", (
            ("Average penalties · 9-hole rounds", "penalties_per_9_hole_round", False),
            ("Average penalties · 18-hole rounds", "penalties_per_18_hole_round", False),
            ("Penalties per hole", "penalties_per_hole", False),
            ("Penalties · 18-hole equivalent", "penalties_18_hole_equivalent", False),
            ("Recorded penalty strokes", "penalty_strokes", True),
        )),
        ("Short game", (
            ("Up-and-down success", "up_and_down_pct", False),
            ("Up-and-down successes", "up_and_down_successes", True),
            ("Up-and-down attempts", "up_and_down_attempts", True),
            ("Sand save success", "sand_save_pct", False),
            ("Successful sand saves", "sand_saves", True),
            ("Bunker visits", "bunker_visits", True),
        )),
    )

    def __init__(self, master, database: Database):
        super().__init__(master, fg_color="transparent")
        self.database = database

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(20, 8))
        ctk.CTkLabel(
            header,
            text="Home / Dashboard",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).pack(side="left", anchor="w")
        ctk.CTkButton(header, text="Refresh", width=90, command=self.refresh).pack(
            side="right", padx=(8, 0)
        )
        self.content = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.content.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        self.refresh()

    def refresh(self) -> None:
        """Reload records so saved, edited, and deleted rounds are reflected."""
        for child in self.content.winfo_children():
            child.destroy()
        view = build_dashboard_view(self.database.list_rounds())
        if view["is_empty"]:
            self.content.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(
                self.content,
                text="No rounds recorded yet\n\nEnter a round to see your scoring, putting, driving, accuracy, and short-game summaries here.",
                justify="left",
                anchor="w",
                wraplength=700,
                font=ctk.CTkFont(size=16),
            ).grid(row=0, column=0, sticky="ew", padx=12, pady=24)
            self._recommendation_panel(1, view["recommendations"], columns=1)
            return

        for column in (0, 1):
            self.content.grid_columnconfigure(column, weight=1, uniform="dashboard_cards")
        for index, (title, metric_specs) in enumerate(self.METRIC_CARDS):
            card = ctk.CTkFrame(self.content, corner_radius=12)
            card.grid(row=index // 2, column=index % 2, sticky="nsew", padx=7, pady=7)
            ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=17, weight="bold")).pack(
                anchor="w", padx=14, pady=(12, 6)
            )
            for label, key, count in metric_specs:
                self._metric_row(card, label, view["metrics"][key], count=count)

        recent_row = (len(self.METRIC_CARDS) + 1) // 2
        self._recent_rounds(view["recent_rounds"], recent_row)
        self._recommendation_panel(
            recent_row + 1,
            view["recommendations"],
            columns=2,
        )

    @staticmethod
    def _metric_row(parent, label: str, metric: dict[str, Any], *, count: bool = False) -> None:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=4)
        value = format_metric(metric, count=count)
        ctk.CTkLabel(row, text=label, anchor="w", justify="left").pack(
            anchor="w", fill="x"
        )
        ctk.CTkLabel(
            row,
            text=f"{value}   ·   {sample_text(metric)}",
            anchor="w",
            justify="left",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(anchor="w", fill="x", padx=(8, 0))

    def _recent_rounds(self, rounds: list[dict[str, Any]], grid_row: int) -> None:
        card = ctk.CTkFrame(self.content, corner_radius=12)
        card.grid(row=grid_row, column=0, columnspan=2, sticky="nsew", padx=7, pady=7)
        ctk.CTkLabel(
            card,
            text="Recent rounds",
            font=ctk.CTkFont(size=17, weight="bold"),
        ).pack(anchor="w", padx=14, pady=(12, 6))
        for round_record in rounds:
            course = f" · {round_record['course_name']}" if round_record.get("course_name") else ""
            line = (
                f"{round_record['round_date']} · {round_record['holes_played']} holes · "
                f"{round_record['gross_score']} strokes{course}"
            )
            ctk.CTkLabel(card, text=line, anchor="w").pack(fill="x", padx=16, pady=4)

    def _recommendation_panel(
        self,
        grid_row: int,
        recommendations: dict[str, Any],
        *,
        columns: int,
    ) -> None:
        card = ctk.CTkFrame(self.content, corner_radius=12)
        card.grid(row=grid_row, column=0, columnspan=columns, sticky="ew", padx=7, pady=7)
        ctk.CTkLabel(
            card,
            text="Improvement recommendations",
            font=ctk.CTkFont(size=17, weight="bold"),
        ).pack(anchor="w", padx=14, pady=(12, 4))
        triggered = recommendations["recommendations"]
        if not triggered:
            evaluations = recommendations["evaluations"].values()
            message = (
                "Not enough data yet for some recommendation thresholds."
                if any(
                    item["recommendation_status"] == "insufficient_data"
                    for item in evaluations
                )
                else "No recommendations triggered by the recorded metrics."
            )
            ctk.CTkLabel(
                card,
                text=message,
                anchor="w",
                justify="left",
                wraplength=700,
            ).pack(anchor="w", padx=14, pady=(0, 12))
            return

        for item in triggered:
            text = (
                f"{item['label']}: {item['value_display']} "
                f"(threshold {item['threshold_display']}; sample "
                f"{item['sample_size']:,} {item['sample_unit']}). "
                f"{item['practice_recommendation']}"
            )
            ctk.CTkLabel(
                card,
                text=text,
                anchor="w",
                justify="left",
                wraplength=700,
            ).pack(anchor="w", padx=14, pady=(0, 8))
