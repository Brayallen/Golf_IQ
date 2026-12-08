"""Personalized, data-driven practice plans for the Improvement Coach."""

from __future__ import annotations

import customtkinter as ctk

from calculations.recommendations import generate_recommendations
from calculations.statistics import calculate_statistics
from database import Database, DatabaseError, ValidationError
from screens.theme import COLORS, CORNER_RADIUS, FONT_SIZES, SPACE, font


HANDEDNESS_OPTIONS = {
    "Not set": None,
    "Right-handed": "right",
    "Left-handed": "left",
}


class ImprovementCoachScreen(ctk.CTkFrame):
    """Display independently evaluated metrics and their practical drills."""

    def __init__(self, master, database: Database):
        super().__init__(master, fg_color=COLORS["ivory"])
        self.database = database

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=SPACE["xl"], pady=(SPACE["xl"], SPACE["sm"]))
        ctk.CTkLabel(
            header,
            text="Improvement Coach",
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
        ).pack(
            side="right"
        )

        profile = ctk.CTkFrame(
            self,
            fg_color=COLORS["white"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=CORNER_RADIUS["card"],
        )
        profile.pack(fill="x", padx=SPACE["xl"], pady=(0, SPACE["sm"]))
        ctk.CTkLabel(
            profile,
            text="Golfer handedness (used only to tailor possible driving factors):",
            text_color=COLORS["charcoal"],
            anchor="w",
            font=font(FONT_SIZES["body"], "bold"),
        ).pack(side="left", padx=(SPACE["md"], SPACE["sm"]), pady=SPACE["sm"])
        self.handedness_var = ctk.StringVar(value="Not set")
        self.handedness_menu = ctk.CTkOptionMenu(
            profile,
            variable=self.handedness_var,
            values=list(HANDEDNESS_OPTIONS),
            command=self._save_handedness,
            width=150,
            fg_color=COLORS["forest"],
            button_color=COLORS["fairway"],
            button_hover_color=COLORS["forest"],
            text_color=COLORS["white"],
            corner_radius=CORNER_RADIUS["control"],
            font=font(FONT_SIZES["caption"], "bold"),
        )
        self.handedness_menu.pack(side="left", pady=SPACE["sm"])
        self.preference_message = ctk.CTkLabel(
            profile,
            text="",
            anchor="w",
            font=font(FONT_SIZES["caption"]),
        )
        self.preference_message.pack(side="left", padx=SPACE["sm"])

        ctk.CTkLabel(
            self,
            text="Each category is evaluated independently. Suggested factors are practice hypotheses, not swing diagnoses.",
            text_color=COLORS["muted"],
            anchor="w",
            justify="left",
            wraplength=800,
            font=font(FONT_SIZES["body"]),
        ).pack(fill="x", padx=SPACE["xl"], pady=(0, SPACE["sm"]))
        self.content = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            scrollbar_button_color=COLORS["fairway"],
            scrollbar_button_hover_color=COLORS["forest"],
        )
        self.content.pack(fill="both", expand=True, padx=SPACE["lg"], pady=(0, SPACE["md"]))
        self.refresh()

    def _save_handedness(self, selected: str) -> None:
        try:
            self.database.save_user_preferences(HANDEDNESS_OPTIONS[selected])
        except (DatabaseError, ValidationError) as exc:
            self.preference_message.configure(
                text=f"Could not save preference: {exc}",
                text_color=COLORS["danger"],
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
            text_color=COLORS["fairway"],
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
                text_color=COLORS["muted"],
                anchor="w",
                justify="left",
                wraplength=760,
                font=font(FONT_SIZES["body"]),
            ).pack(fill="x", padx=SPACE["lg"], pady=SPACE["lg"])

        for evaluation in recommendations["evaluations"].values():
            self._evaluation_card(evaluation)

    def _evaluation_card(self, evaluation: dict) -> None:
        status = evaluation["recommendation_status"]
        border_color = {
            "recommendation": COLORS["gold"],
            "no_recommendation": COLORS["fairway"],
            "insufficient_data": COLORS["border"],
            "unavailable": COLORS["border"],
        }.get(status, COLORS["border"])
        card = ctk.CTkFrame(
            self.content,
            fg_color=COLORS["white"],
            border_color=border_color,
            border_width=2 if status == "recommendation" else 1,
            corner_radius=CORNER_RADIUS["card"],
        )
        card.pack(fill="x", padx=7, pady=SPACE["sm"])
        ctk.CTkLabel(
            card,
            text=evaluation["label"],
            text_color=COLORS["forest"],
            font=font(FONT_SIZES["section_title"], "bold"),
            anchor="w",
        ).pack(fill="x", padx=SPACE["md"], pady=(SPACE["md"], SPACE["xs"]))

        details = (
            ("Current metric", evaluation["value_display"]),
            ("Threshold", evaluation["threshold_display"]),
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
            "recommendation": COLORS["warning"],
            "no_recommendation": COLORS["fairway"],
            "insufficient_data": COLORS["muted"],
            "unavailable": COLORS["muted"],
        }
        for label, value in details:
            text_color = status_colors.get(status, COLORS["muted"]) if label == "Status" else COLORS["charcoal"]
            ctk.CTkLabel(
                card,
                text=f"{label}: {value}",
                anchor="w",
                justify="left",
                wraplength=760,
                text_color=text_color,
                font=font(FONT_SIZES["caption"], "bold") if label == "Status" else font(FONT_SIZES["caption"]),
            ).pack(fill="x", padx=SPACE["md"], pady=2)

        if status != "recommendation":
            ctk.CTkLabel(
                card,
                text=(
                    "A practice plan will appear when more data is available."
                    if status in {"insufficient_data", "unavailable"}
                    else "This metric does not currently meet its recommendation rule."
                ),
                anchor="w",
                justify="left",
                wraplength=760,
                text_color=COLORS["muted"],
                font=font(FONT_SIZES["caption"]),
            ).pack(fill="x", padx=SPACE["md"], pady=(SPACE["xs"], SPACE["md"]))
            return

        ctk.CTkLabel(
            card,
            text="PERFORMANCE FINDING",
            text_color=COLORS["muted"],
            font=font(FONT_SIZES["caption"], "bold"),
            anchor="w",
        ).pack(fill="x", padx=SPACE["md"], pady=(SPACE["sm"], 2))
        ctk.CTkLabel(
            card,
            text=evaluation["why_recommended"],
            anchor="w",
            justify="left",
            wraplength=760,
            text_color=COLORS["charcoal"],
            font=font(FONT_SIZES["body"]),
        ).pack(fill="x", padx=SPACE["md"], pady=(0, SPACE["xs"]))
        ctk.CTkLabel(
            card,
            text="POTENTIAL CONTRIBUTING FACTORS",
            text_color=COLORS["muted"],
            font=font(FONT_SIZES["caption"], "bold"),
            anchor="w",
        ).pack(fill="x", padx=SPACE["md"], pady=(SPACE["xs"], 2))
        ctk.CTkLabel(
            card,
            text=" ".join(evaluation["potential_factors"]),
            anchor="w",
            justify="left",
            wraplength=760,
            text_color=COLORS["charcoal"],
            font=font(FONT_SIZES["body"]),
        ).pack(fill="x", padx=SPACE["md"], pady=(0, SPACE["sm"]))
        ctk.CTkLabel(
            card,
            text="RECOMMENDED PRACTICE",
            anchor="w",
            justify="left",
            wraplength=760,
            text_color=COLORS["forest"],
            font=font(FONT_SIZES["caption"], "bold"),
        ).pack(fill="x", padx=SPACE["md"], pady=(SPACE["xs"], 2))
        ctk.CTkLabel(
            card,
            text=evaluation["practice_recommendation"],
            anchor="w",
            justify="left",
            wraplength=760,
            text_color=COLORS["charcoal"],
            font=font(FONT_SIZES["body"], "bold"),
        ).pack(fill="x", padx=SPACE["md"], pady=(0, SPACE["xs"]))

        for drill in evaluation["practice_drills"]:
            self._drill_card(card, drill)

        ctk.CTkLabel(card, text="", height=SPACE["xs"]).pack()

    def _drill_card(self, parent, drill: dict) -> None:
        drill_frame = ctk.CTkFrame(
            parent,
            corner_radius=CORNER_RADIUS["control"],
            fg_color=COLORS["sage"],
            border_color=COLORS["border"],
            border_width=1,
        )
        drill_frame.pack(fill="x", padx=SPACE["md"], pady=SPACE["xs"])
        ctk.CTkLabel(
            drill_frame,
            text=f"{drill['name']} · {drill['performance_category']}",
            font=font(FONT_SIZES["card_title"], "bold"),
            text_color=COLORS["forest"],
            anchor="w",
        ).pack(fill="x", padx=SPACE["md"], pady=(SPACE["md"], SPACE["xs"]))
        ctk.CTkLabel(
            drill_frame,
            text=f"Purpose: {drill['purpose']}",
            anchor="w",
            justify="left",
            wraplength=720,
            text_color=COLORS["charcoal"],
            font=font(FONT_SIZES["caption"]),
        ).pack(fill="x", padx=SPACE["md"], pady=2)
        ctk.CTkLabel(
            drill_frame,
            text="Equipment: " + ", ".join(drill["equipment_required"]),
            anchor="w",
            justify="left",
            wraplength=720,
            text_color=COLORS["charcoal"],
            font=font(FONT_SIZES["caption"], "bold"),
        ).pack(fill="x", padx=SPACE["md"], pady=2)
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
            text_color=COLORS["charcoal"],
            font=font(FONT_SIZES["caption"]),
        ).pack(fill="x", padx=SPACE["md"], pady=2)
        ctk.CTkLabel(
            drill_frame,
            text=f"Suggested practice: {drill['suggested_repetitions_or_duration']}",
            anchor="w",
            justify="left",
            wraplength=720,
            text_color=COLORS["charcoal"],
            font=font(FONT_SIZES["caption"]),
        ).pack(fill="x", padx=SPACE["md"], pady=2)
        ctk.CTkLabel(
            drill_frame,
            text=f"Measurable goal: {drill['measurable_objective']}",
            anchor="w",
            justify="left",
            wraplength=720,
            text_color=COLORS["forest"],
            font=font(FONT_SIZES["caption"], "bold"),
        ).pack(fill="x", padx=SPACE["md"], pady=(2, SPACE["md"]))
