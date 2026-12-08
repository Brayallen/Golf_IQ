"""Personalized, data-driven practice plans for the Improvement Coach."""

from __future__ import annotations

import customtkinter as ctk

from calculations.recommendations import generate_recommendations
from calculations.statistics import calculate_statistics
from database import Database, DatabaseError, ValidationError


HANDEDNESS_OPTIONS = {
    "Not set": None,
    "Right-handed": "right",
    "Left-handed": "left",
}


class ImprovementCoachScreen(ctk.CTkFrame):
    """Display independently evaluated metrics and their practical drills."""

    def __init__(self, master, database: Database):
        super().__init__(master, fg_color="transparent")
        self.database = database

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(20, 6))
        ctk.CTkLabel(
            header,
            text="Improvement Coach",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).pack(side="left", anchor="w")
        ctk.CTkButton(header, text="Refresh", width=90, command=self.refresh).pack(
            side="right"
        )

        profile = ctk.CTkFrame(self, fg_color="transparent")
        profile.pack(fill="x", padx=24, pady=(0, 8))
        ctk.CTkLabel(
            profile,
            text="Golfer handedness (used only to tailor possible driving factors):",
            anchor="w",
        ).pack(side="left", padx=(0, 10))
        self.handedness_var = ctk.StringVar(value="Not set")
        self.handedness_menu = ctk.CTkOptionMenu(
            profile,
            variable=self.handedness_var,
            values=list(HANDEDNESS_OPTIONS),
            command=self._save_handedness,
            width=150,
        )
        self.handedness_menu.pack(side="left")
        self.preference_message = ctk.CTkLabel(
            profile,
            text="",
            anchor="w",
        )
        self.preference_message.pack(side="left", padx=10)

        ctk.CTkLabel(
            self,
            text="Each category is evaluated independently. Suggested factors are practice hypotheses, not swing diagnoses.",
            anchor="w",
            justify="left",
            wraplength=800,
        ).pack(fill="x", padx=24, pady=(0, 8))
        self.content = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.content.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        self.refresh()

    def _save_handedness(self, selected: str) -> None:
        try:
            self.database.save_user_preferences(HANDEDNESS_OPTIONS[selected])
        except (DatabaseError, ValidationError) as exc:
            self.preference_message.configure(
                text=f"Could not save preference: {exc}",
                text_color="#d9534f",
            )
            preferences = self.database.get_user_preferences()
            reverse = {
                value: label for label, value in HANDEDNESS_OPTIONS.items()
            }
            self.handedness_var.set(
                reverse[preferences.get("golfer_handedness")]
            )
            return
        self.preference_message.configure(
            text="Preference saved.",
            text_color="#2e8b57",
        )
        self.refresh()

    def refresh(self) -> None:
        """Recalculate evaluations and drill choices from the current database."""
        for child in self.content.winfo_children():
            child.destroy()

        rounds = self.database.list_rounds()
        preferences = self.database.get_user_preferences()
        handedness = preferences.get("golfer_handedness")
        display_handedness = {
            value: label for label, value in HANDEDNESS_OPTIONS.items()
        }
        self.handedness_var.set(display_handedness[handedness])

        recommendations = generate_recommendations(
            calculate_statistics(rounds),
            golfer_handedness=handedness,
        )
        if not rounds:
            ctk.CTkLabel(
                self.content,
                text="No rounds recorded yet. Enter performance details to build a personalized practice plan.",
                anchor="w",
                justify="left",
                wraplength=760,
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

        details = (
            ("Recorded metric", evaluation["value_display"]),
            ("Recommendation threshold", evaluation["threshold_display"]),
            (
                "Contributing sample",
                f"{evaluation['sample_size']:,} {evaluation['sample_unit']} "
                f"(minimum {evaluation['minimum_sample_size']:,} "
                f"{evaluation['sample_unit']})",
            ),
            ("Status", evaluation["message"]),
            ("Performance pattern", evaluation["performance_pattern"]),
        )
        status_colors = {
            "recommendation": ("#9b3d19", "#f0b06b"),
            "no_recommendation": ("#326b42", "#8fd19e"),
        }
        for label, value in details:
            text_color = (
                status_colors.get(
                    evaluation["recommendation_status"],
                    ("gray40", "gray75"),
                )
                if label == "Status"
                else ("gray40", "gray75")
            )
            ctk.CTkLabel(
                card,
                text=f"{label}: {value}",
                anchor="w",
                justify="left",
                wraplength=760,
                text_color=text_color,
                font=ctk.CTkFont(weight="bold") if label == "Status" else None,
            ).pack(fill="x", padx=14, pady=2)

        if evaluation["recommendation_status"] != "recommendation":
            ctk.CTkLabel(
                card,
                text="A practice plan will appear when this metric meets its rule and sample requirement.",
                anchor="w",
                justify="left",
                wraplength=760,
                text_color=("gray35", "gray75"),
            ).pack(fill="x", padx=14, pady=(4, 12))
            return

        ctk.CTkLabel(
            card,
            text=f"Why this recommendation: {evaluation['why_recommended']}",
            anchor="w",
            justify="left",
            wraplength=760,
        ).pack(fill="x", padx=14, pady=(6, 2))
        ctk.CTkLabel(
            card,
            text="Potential factors: " + " ".join(evaluation["potential_factors"]),
            anchor="w",
            justify="left",
            wraplength=760,
        ).pack(fill="x", padx=14, pady=2)
        ctk.CTkLabel(
            card,
            text=evaluation["practice_recommendation"],
            anchor="w",
            justify="left",
            wraplength=760,
            font=ctk.CTkFont(weight="bold"),
        ).pack(fill="x", padx=14, pady=(4, 2))

        for drill in evaluation["practice_drills"]:
            self._drill_card(card, drill)

        ctk.CTkLabel(card, text="", height=3).pack()

    def _drill_card(self, parent, drill: dict) -> None:
        drill_frame = ctk.CTkFrame(parent, corner_radius=8, fg_color=("gray90", "gray17"))
        drill_frame.pack(fill="x", padx=14, pady=5)
        ctk.CTkLabel(
            drill_frame,
            text=f"{drill['name']} · {drill['performance_category']}",
            font=ctk.CTkFont(size=15, weight="bold"),
            anchor="w",
        ).pack(fill="x", padx=12, pady=(9, 3))
        ctk.CTkLabel(
            drill_frame,
            text=f"Purpose: {drill['purpose']}",
            anchor="w",
            justify="left",
            wraplength=720,
        ).pack(fill="x", padx=12, pady=2)
        ctk.CTkLabel(
            drill_frame,
            text="Equipment: " + ", ".join(drill["equipment_required"]),
            anchor="w",
            justify="left",
            wraplength=720,
        ).pack(fill="x", padx=12, pady=2)
        instructions = "\n".join(
            f"{index}. {step}"
            for index, step in enumerate(drill["instructions"], start=1)
        )
        ctk.CTkLabel(
            drill_frame,
            text=f"How to practice:\n{instructions}",
            anchor="w",
            justify="left",
            wraplength=720,
        ).pack(fill="x", padx=12, pady=2)
        ctk.CTkLabel(
            drill_frame,
            text=f"Suggested practice: {drill['suggested_repetitions_or_duration']}",
            anchor="w",
            justify="left",
            wraplength=720,
        ).pack(fill="x", padx=12, pady=2)
        ctk.CTkLabel(
            drill_frame,
            text=f"Measurable goal: {drill['measurable_objective']}",
            anchor="w",
            justify="left",
            wraplength=720,
        ).pack(fill="x", padx=12, pady=(2, 9))
