"""Threshold-based practice recommendations for the user's recorded rounds."""

from __future__ import annotations

import customtkinter as ctk

from calculations.recommendations import generate_recommendations
from calculations.statistics import calculate_statistics
from database import Database


class ImprovementCoachScreen(ctk.CTkFrame):
    """Display every recommendation rule independently, without cross-ranking."""

    def __init__(self, master, database: Database):
        super().__init__(master, fg_color="transparent")
        self.database = database

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(20, 8))
        ctk.CTkLabel(
            header,
            text="Improvement Coach",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).pack(side="left", anchor="w")
        ctk.CTkButton(header, text="Refresh", width=90, command=self.refresh).pack(
            side="right"
        )
        self.content = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.content.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        self.refresh()

    def refresh(self) -> None:
        """Recalculate evaluations from current database records."""
        for child in self.content.winfo_children():
            child.destroy()

        rounds = self.database.list_rounds()
        recommendations = generate_recommendations(calculate_statistics(rounds))
        if not rounds:
            ctk.CTkLabel(
                self.content,
                text="No rounds recorded yet. Enter rounds with performance details to build a personalized practice plan.",
                anchor="w",
                justify="left",
                wraplength=700,
                font=ctk.CTkFont(size=16),
            ).pack(fill="x", padx=12, pady=16)

        for evaluation in recommendations["evaluations"].values():
            self._evaluation_card(evaluation)

    def _evaluation_card(self, evaluation: dict) -> None:
        card = ctk.CTkFrame(self.content, corner_radius=12)
        card.pack(fill="x", padx=7, pady=6)
        ctk.CTkLabel(
            card,
            text=evaluation["label"],
            font=ctk.CTkFont(size=17, weight="bold"),
            anchor="w",
        ).pack(fill="x", padx=14, pady=(12, 4))
        ctk.CTkLabel(
            card,
            text=f"Recorded value: {evaluation['value_display']}",
            anchor="w",
        ).pack(fill="x", padx=14, pady=2)
        ctk.CTkLabel(
            card,
            text=f"Threshold: {evaluation['threshold_display']}",
            anchor="w",
        ).pack(fill="x", padx=14, pady=2)
        ctk.CTkLabel(
            card,
            text=(
                f"Sample: {evaluation['sample_size']:,} of "
                f"{evaluation['minimum_sample_size']:,} minimum "
                f"{evaluation['sample_unit']}"
            ),
            anchor="w",
        ).pack(fill="x", padx=14, pady=2)
        status_label = ctk.CTkLabel(
            card,
            text=evaluation["message"],
            anchor="w",
            font=ctk.CTkFont(weight="bold"),
        )
        status_label.pack(
            fill="x",
            padx=14,
            pady=(2, 12) if evaluation["practice_recommendation"] is None else 2,
        )

        practice = evaluation["practice_recommendation"]
        if practice is not None:
            ctk.CTkLabel(
                card,
                text=practice,
                anchor="w",
                justify="left",
                wraplength=700,
            ).pack(fill="x", padx=14, pady=(2, 12))
