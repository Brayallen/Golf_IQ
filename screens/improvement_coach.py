"""Personalized, data-driven practice plans for the Improvement Coach."""

from __future__ import annotations

import re
import webbrowser
from tkinter import messagebox
from typing import Any
from urllib.parse import parse_qs, urlsplit

import customtkinter as ctk

from calculations.next_round_focus import build_next_round_focus
from calculations.recommendations import generate_recommendations
from calculations.statistics import calculate_statistics
from database import Database, DatabaseError, ValidationError
from screens.theme import COLORS, CORNER_RADIUS, FONT_SIZES, SPACE, ScrollableFrame, font


HANDEDNESS_OPTIONS = {
    "Not set": None,
    "Right-handed": "right",
    "Left-handed": "left",
}

_YOUTUBE_VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")
_VIDEO_MATCH_LABELS = {
    "demonstration": "Exact drill demonstration",
    "related_instruction": "Related instruction",
}


def _is_supported_video_url(url: str) -> bool:
    parsed = urlsplit(url)
    video_ids = parse_qs(parsed.query).get("v", [])
    return (
        parsed.scheme == "https"
        and parsed.netloc == "www.youtube.com"
        and parsed.path == "/watch"
        and len(video_ids) == 1
        and _YOUTUBE_VIDEO_ID.fullmatch(video_ids[0]) is not None
    )


def _open_verified_video(url: str) -> None:
    if not _is_supported_video_url(url):
        raise ValueError("Only verified YouTube watch links can be opened.")
    try:
        opened = webbrowser.open_new_tab(url)
    except (OSError, webbrowser.Error) as exc:
        raise OSError(f"Could not open the instruction video: {exc}") from exc
    if not opened:
        raise OSError("No browser was available to open the instruction video.")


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
            text="Golfer handedness",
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
            dropdown_fg_color=COLORS["forest"],
            dropdown_hover_color=COLORS["fairway"],
            dropdown_text_color=COLORS["white"],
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
            text="Recommendations use recorded performance. Handedness only tailors possible driving factors; these are practice hypotheses, not diagnoses.",
            text_color=COLORS["muted"],
            anchor="w",
            justify="left",
            wraplength=800,
            font=font(FONT_SIZES["body"]),
        ).pack(fill="x", padx=SPACE["xl"], pady=(0, SPACE["sm"]))
        self.content = ScrollableFrame(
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
        self._collapsible_cards: dict[str, tuple[ctk.CTkFrame, ctk.CTkButton, bool]] = {}

        rounds = self.database.list_rounds()
        clubs = self.database.get_club_distances()
        preferences = self.database.get_user_preferences()
        handedness = preferences.get("golfer_handedness")
        display_handedness = {
            value: label for label, value in HANDEDNESS_OPTIONS.items()
        }
        self.handedness_var.set(display_handedness[handedness])

        statistics = calculate_statistics(rounds)
        recommendations = generate_recommendations(
            statistics,
            golfer_handedness=handedness,
        )
        focus_points = build_next_round_focus(
            statistics,
            recommendations,
            rounds,
            clubs,
        )
        has_insufficient_data = any(
            item["recommendation_status"] in {"insufficient_data", "unavailable"}
            for item in recommendations["evaluations"].values()
        )
        self._next_round_focus_section(focus_points, has_insufficient_data)
        self._coach_overview(len(recommendations["recommendations"]))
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

    def _next_round_focus_section(
        self,
        focus_points: list[dict[str, Any]],
        has_insufficient_data: bool,
    ) -> None:
        section = ctk.CTkFrame(
            self.content,
            fg_color=COLORS["forest"],
            border_color=COLORS["gold"],
            border_width=1,
            corner_radius=CORNER_RADIUS["card"],
        )
        section.pack(fill="x", padx=7, pady=(SPACE["sm"], SPACE["md"]))
        count = len(focus_points)
        subtitles = {
            0: "Record more rounds to reveal supported focus points.",
            1: "One data-supported adjustment for your next round.",
            2: "Two data-supported adjustments for your next round.",
            3: "Three intentional adjustments for your next round.",
        }
        ctk.CTkLabel(
            section,
            text="Next Round Focus",
            text_color=COLORS["white"],
            font=font(FONT_SIZES["section_title"], "bold"),
            anchor="w",
        ).pack(fill="x", padx=SPACE["md"], pady=(SPACE["md"], 2))
        ctk.CTkLabel(
            section,
            text=subtitles.get(count, "Data-supported adjustments for your next round."),
            text_color=COLORS["gold"],
            font=font(FONT_SIZES["body"], "bold"),
            anchor="w",
            justify="left",
            wraplength=720,
        ).pack(fill="x", padx=SPACE["md"], pady=(0, SPACE["sm"]))

        if not focus_points:
            ctk.CTkLabel(
                section,
                text=(
                    "Record more complete round data to develop reliable focus "
                    "points; missing statistics are not treated as zero."
                    if has_insufficient_data
                    else "No recorded metric currently meets a recommendation "
                    "threshold, so no unsupported priority is invented."
                ),
                text_color=COLORS["white"],
                font=font(FONT_SIZES["body"]),
                anchor="w",
                justify="left",
                wraplength=720,
            ).pack(fill="x", padx=SPACE["md"], pady=(0, SPACE["md"]))
            return

        for focus in focus_points:
            card = ctk.CTkFrame(
                section,
                fg_color=COLORS["white"],
                corner_radius=CORNER_RADIUS["control"],
            )
            card.pack(fill="x", padx=SPACE["md"], pady=(0, SPACE["sm"]))
            ctk.CTkLabel(
                card,
                text=f"Priority {focus['priority']} · {focus['title']}",
                text_color=COLORS["forest"],
                font=font(FONT_SIZES["card_title"], "bold"),
                anchor="w",
                justify="left",
                wraplength=720,
            ).pack(fill="x", padx=SPACE["md"], pady=(SPACE["sm"], 2))
            ctk.CTkLabel(
                card,
                text=(
                    "Supporting data: "
                    + " · ".join(
                        f"{item['label']}: {item['value']} "
                        f"(sample: {item['sample']})"
                        for item in focus["supporting_statistics"]
                    )
                ),
                text_color=COLORS["charcoal"],
                font=font(FONT_SIZES["caption"]),
                anchor="w",
                justify="left",
                wraplength=720,
            ).pack(fill="x", padx=SPACE["md"], pady=2)
            ctk.CTkLabel(
                card,
                text=f"Why this focus: {focus['why_selected']}",
                text_color=COLORS["charcoal"],
                font=font(FONT_SIZES["caption"]),
                anchor="w",
                justify="left",
                wraplength=720,
            ).pack(fill="x", padx=SPACE["md"], pady=2)
            ctk.CTkLabel(
                card,
                text=f"On-course strategy: {focus['strategy']}",
                text_color=COLORS["charcoal"],
                font=font(FONT_SIZES["body"]),
                anchor="w",
                justify="left",
                wraplength=720,
            ).pack(fill="x", padx=SPACE["md"], pady=(2, SPACE["sm"]))
            goal = ctk.CTkFrame(
                card,
                fg_color=COLORS["sage"],
                corner_radius=CORNER_RADIUS["control"],
            )
            goal.pack(fill="x", padx=SPACE["sm"], pady=(0, SPACE["sm"]))
            ctk.CTkLabel(
                goal,
                text=f"Measurable goal: {focus['goal']}",
                text_color=COLORS["forest"],
                font=font(FONT_SIZES["caption"], "bold"),
                anchor="w",
                justify="left",
                wraplength=700,
            ).pack(fill="x", padx=SPACE["sm"], pady=SPACE["sm"])

        ctk.CTkLabel(
            section,
            text=(
                "Priority order uses normalized threshold severity, sample support, "
                "validated worsening trends, and supported patterns; it does not "
                "estimate strokes saved."
            ),
            text_color=COLORS["ivory"],
            font=font(FONT_SIZES["caption"]),
            anchor="w",
            justify="left",
            wraplength=720,
        ).pack(fill="x", padx=SPACE["md"], pady=(0, SPACE["md"]))

    def _coach_overview(self, recommendation_count: int) -> None:
        overview = ctk.CTkFrame(
            self.content,
            fg_color=COLORS["white"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=CORNER_RADIUS["card"],
        )
        overview.pack(fill="x", padx=7, pady=(SPACE["sm"], SPACE["xs"]))
        count_label = "category" if recommendation_count == 1 else "categories"
        ctk.CTkLabel(
            overview,
            text=f"{recommendation_count:,} {count_label} receiving practice recommendations",
            text_color=COLORS["forest"],
            font=font(FONT_SIZES["body"], "bold"),
            anchor="w",
        ).pack(side="left", padx=SPACE["md"], pady=SPACE["md"])
        controls = ctk.CTkFrame(overview, fg_color="transparent")
        controls.pack(side="right", padx=SPACE["sm"], pady=SPACE["sm"])
        ctk.CTkButton(
            controls,
            text="Expand All",
            width=92,
            height=32,
            command=lambda: self._set_all_expanded(True),
            fg_color=COLORS["sage"],
            hover_color=COLORS["border"],
            text_color=COLORS["charcoal"],
            corner_radius=CORNER_RADIUS["control"],
            font=font(FONT_SIZES["caption"], "bold"),
        ).pack(side="left", padx=SPACE["xs"])
        ctk.CTkButton(
            controls,
            text="Collapse All",
            width=98,
            height=32,
            command=lambda: self._set_all_expanded(False),
            fg_color=COLORS["sage"],
            hover_color=COLORS["border"],
            text_color=COLORS["charcoal"],
            corner_radius=CORNER_RADIUS["control"],
            font=font(FONT_SIZES["caption"], "bold"),
        ).pack(side="left")

    def _set_expanded(self, metric_key: str, expanded: bool) -> None:
        body, button, _ = self._collapsible_cards[metric_key]
        if expanded:
            body.pack(fill="x", padx=SPACE["md"], pady=(0, SPACE["md"]))
        else:
            body.pack_forget()
        button.configure(text="⌃" if expanded else "⌄")
        self._collapsible_cards[metric_key] = (body, button, expanded)

    def _set_all_expanded(self, expanded: bool) -> None:
        for metric_key in self._collapsible_cards:
            self._set_expanded(metric_key, expanded)

    def _evaluation_card(self, evaluation: dict) -> None:
        status = evaluation["recommendation_status"]
        metric_key = evaluation["metric_key"]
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
        header = ctk.CTkFrame(card, fg_color="transparent")
        header.pack(fill="x", padx=SPACE["md"], pady=(SPACE["sm"], 0))
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            header,
            text=evaluation["label"],
            text_color=COLORS["forest"],
            font=font(FONT_SIZES["card_title"], "bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="w")
        status_colors = {
            "recommendation": COLORS["warning"],
            "no_recommendation": COLORS["fairway"],
            "insufficient_data": COLORS["muted"],
            "unavailable": COLORS["muted"],
        }
        ctk.CTkLabel(
            header,
            text=evaluation["message"].upper(),
            text_color=status_colors.get(status, COLORS["muted"]),
            font=font(FONT_SIZES["caption"], "bold"),
            anchor="e",
        ).grid(row=0, column=1, sticky="e", padx=SPACE["sm"])
        toggle = ctk.CTkButton(
            header,
            text="⌄",
            width=32,
            height=30,
            command=lambda key=metric_key: self._set_expanded(
                key, not self._collapsible_cards[key][2]
            ),
            fg_color=COLORS["sage"],
            hover_color=COLORS["border"],
            text_color=COLORS["forest"],
            corner_radius=CORNER_RADIUS["control"],
            font=font(FONT_SIZES["body"], "bold"),
        )
        toggle.grid(row=0, column=2, sticky="e")
        drill_count = len(evaluation["practice_drills"])
        ctk.CTkLabel(
            card,
            text=(
                f"Current: {evaluation['value_display']}  ·  "
                f"Threshold: {evaluation['threshold_display']}  ·  "
                f"{drill_count:,} {'drill' if drill_count == 1 else 'drills'}"
            ),
            text_color=COLORS["charcoal"],
            anchor="w",
            justify="left",
            wraplength=700,
            font=font(FONT_SIZES["caption"]),
        ).pack(fill="x", padx=SPACE["md"], pady=(2, SPACE["sm"]))
        body = ctk.CTkFrame(card, fg_color="transparent")
        self._collapsible_cards[metric_key] = (body, toggle, False)
        ctk.CTkLabel(
            body,
            text=(
                f"Contributing sample: {evaluation['sample_size']:,} "
                f"{evaluation['sample_unit']} (minimum "
                f"{evaluation['minimum_sample_size']:,} {evaluation['sample_unit']})"
            ),
            text_color=COLORS["muted"],
            anchor="w",
            font=font(FONT_SIZES["caption"]),
        ).pack(fill="x", pady=2)
        ctk.CTkLabel(
            body,
            text=f"Performance pattern: {evaluation['performance_pattern']}",
            text_color=COLORS["charcoal"],
            anchor="w",
            justify="left",
            wraplength=700,
            font=font(FONT_SIZES["caption"]),
        ).pack(fill="x", pady=2)
        if status != "recommendation":
            message = (
                "A practice plan will appear when more data is available."
                if status in {"insufficient_data", "unavailable"}
                else "This metric does not currently meet its recommendation rule."
            )
            ctk.CTkLabel(
                body,
                text=message,
                anchor="w",
                justify="left",
                wraplength=700,
                text_color=COLORS["muted"],
                font=font(FONT_SIZES["caption"]),
            ).pack(fill="x", pady=(SPACE["xs"], 0))
            return

        ctk.CTkLabel(
            body,
            text="PERFORMANCE FINDING",
            text_color=COLORS["muted"],
            font=font(FONT_SIZES["caption"], "bold"),
            anchor="w",
        ).pack(fill="x", pady=(SPACE["sm"], 2))
        ctk.CTkLabel(
            body,
            text=evaluation["why_recommended"],
            anchor="w",
            justify="left",
            wraplength=760,
            text_color=COLORS["charcoal"],
            font=font(FONT_SIZES["body"]),
        ).pack(fill="x", pady=(0, SPACE["xs"]))
        ctk.CTkLabel(
            body,
            text="POTENTIAL CONTRIBUTING FACTORS",
            text_color=COLORS["muted"],
            font=font(FONT_SIZES["caption"], "bold"),
            anchor="w",
        ).pack(fill="x", pady=(SPACE["xs"], 2))
        ctk.CTkLabel(
            body,
            text=" ".join(evaluation["potential_factors"]),
            anchor="w",
            justify="left",
            wraplength=760,
            text_color=COLORS["charcoal"],
            font=font(FONT_SIZES["body"]),
        ).pack(fill="x", pady=(0, SPACE["sm"]))
        ctk.CTkLabel(
            body,
            text="RECOMMENDED PRACTICE",
            anchor="w",
            justify="left",
            wraplength=760,
            text_color=COLORS["forest"],
            font=font(FONT_SIZES["caption"], "bold"),
        ).pack(fill="x", pady=(SPACE["xs"], 2))
        ctk.CTkLabel(
            body,
            text=evaluation["practice_recommendation"],
            anchor="w",
            justify="left",
            wraplength=760,
            text_color=COLORS["charcoal"],
            font=font(FONT_SIZES["body"], "bold"),
        ).pack(fill="x", pady=(0, SPACE["xs"]))

        for drill in evaluation["practice_drills"]:
            self._drill_card(body, drill)

    def _drill_card(self, parent, drill: dict) -> None:
        drill_frame = ctk.CTkFrame(
            parent,
            corner_radius=CORNER_RADIUS["control"],
            fg_color=COLORS["sage"],
            border_color=COLORS["border"],
            border_width=1,
        )
        drill_frame.pack(fill="x", padx=SPACE["xs"], pady=SPACE["xs"])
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
        if (
            drill.get("video_url")
            and drill.get("video_title")
            and drill.get("video_instructor")
            and drill.get("video_metadata_checked_on")
            and drill.get("video_match_type") in _VIDEO_MATCH_LABELS
            and _is_supported_video_url(drill["video_url"])
        ):
            ctk.CTkLabel(
                drill_frame,
                text=(
                    f"{_VIDEO_MATCH_LABELS[drill['video_match_type']]}: "
                    f"{drill['video_title']} "
                    f"({drill['video_instructor']})"
                ),
                anchor="w",
                justify="left",
                wraplength=720,
                text_color=COLORS["charcoal"],
                font=font(FONT_SIZES["caption"]),
            ).pack(fill="x", padx=SPACE["md"], pady=(0, SPACE["xs"]))
            ctk.CTkButton(
                drill_frame,
                text="Watch Practice Video",
                command=lambda url=drill["video_url"]: self._launch_drill_video(url),
                fg_color=COLORS["forest"],
                hover_color=COLORS["fairway"],
                text_color=COLORS["white"],
                corner_radius=CORNER_RADIUS["control"],
                font=font(FONT_SIZES["caption"], "bold"),
            ).pack(anchor="w", padx=SPACE["md"], pady=(0, SPACE["md"]))

    def _launch_drill_video(self, url: str) -> None:
        try:
            _open_verified_video(url)
        except (ValueError, OSError, webbrowser.Error) as exc:
            messagebox.showerror(
                "Could not open video",
                str(exc),
                parent=self.winfo_toplevel(),
            )
