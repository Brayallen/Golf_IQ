"""Premium, glanceable Home dashboard using shared calculation results."""

from __future__ import annotations

from typing import Any

import customtkinter as ctk
import tkinter as tk
from PIL import ImageTk

from database import Database
from screens.chart_utils import draw_time_series_chart
from screens.date_format import format_round_date
from screens.hero_image import load_golf_header, render_golf_fallback, render_golf_header
from screens.improvement_coach import ImprovementCoachScreen
from screens.theme import (
    COLORS,
    CORNER_RADIUS,
    FONT_SIZES,
    SPACE,
    ScrollableFrame,
    font,
)
from .dashboard_data import build_dashboard_view, format_metric, sample_text


PRIMARY_METRICS = (
    ("Average score · 18 holes", "score_18_hole", False),
    ("Weighted driving average", "driving_average_yd", False),
    ("Fairway accuracy", "fairway_accuracy_pct", False),
    ("Putts per hole", "putts_per_hole", False),
)

RECENT_ROUND_DATE_WIDTH = 116


def recent_round_summary(round_record: dict[str, Any]) -> str:
    """Return the full literal round summary, including its optional course name."""
    course = f" · {round_record['course_name']}" if round_record.get("course_name") else ""
    return (
        f"{round_record['holes_played']} holes · "
        f"{round_record['gross_score']} strokes{course}"
    )


def recent_round_summary_wraplength(row_width: int) -> int:
    """Reserve room for the date column and wrap the rest within the row."""
    return max(1, row_width - RECENT_ROUND_DATE_WIDTH)


CATEGORY_METRICS = (
    (
        "Scoring",
        (
            ("Average score · 9-hole rounds", "score_9_hole", False),
            ("18-hole-equivalent score", "score_18_hole_equivalent", False),
        ),
    ),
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

        self.content = ScrollableFrame(
            self,
            fg_color="transparent",
            scrollbar_button_color=COLORS["fairway"],
            scrollbar_button_hover_color=COLORS["forest"],
        )
        self.content.pack(fill="both", expand=True, padx=SPACE["lg"], pady=(0, SPACE["md"]))
        self._hero_resize_after_id: str | None = None
        self.refresh()

    def refresh(self) -> None:
        """Reload records so saved, edited, and deleted rounds are reflected."""
        for child in self.content.winfo_children():
            child.destroy()
        preferences = self.database.get_user_preferences()
        view = build_dashboard_view(
            self.database.list_rounds(),
            club_distances=self.database.get_club_distances(),
            golfer_handedness=preferences.get("golfer_handedness"),
        )
        self._hero(view)
        if view["is_empty"]:
            self._score_history(view["score_history"])
            self._empty_state()
            self._next_round_focus_preview(
                view["next_round_focus"],
                view["next_round_focus_has_insufficient_data"],
            )
            self._coach_preview(view["recommendations"])
            return

        self._section_heading(self.content, "At a glance")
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

        self._score_history(view["score_history"])
        self._performance_breakdown(view["metrics"])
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
        self._next_round_focus_preview(
            view["next_round_focus"],
            view["next_round_focus_has_insufficient_data"],
        )
        self._coach_preview(view["recommendations"])

    def _hero(self, view: dict[str, Any]) -> None:
        if self._hero_resize_after_id is not None:
            self.after_cancel(self._hero_resize_after_id)
            self._hero_resize_after_id = None

        hero = ctk.CTkFrame(
            self.content,
            fg_color=COLORS["forest"],
            corner_radius=CORNER_RADIUS["card"],
        )
        hero.pack(fill="x", padx=6, pady=(SPACE["sm"], SPACE["md"]))
        self._hero_source_image = load_golf_header()
        self._hero_photo = None
        latest = view["recent_rounds"][0] if view["recent_rounds"] else None
        round_count = view["round_count"]
        self._hero_stats = (
            f"{round_count:,} {'round' if round_count == 1 else 'rounds'}",
            format_round_date(latest["round_date"]) if latest is not None else "Not recorded",
        )
        self._hero_canvas = tk.Canvas(
            hero,
            height=230,
            background=COLORS["ivory"],
            borderwidth=0,
            highlightthickness=0,
            takefocus=False,
        )
        self._hero_canvas.pack(fill="x")
        self._hero_canvas.bind("<Configure>", self._schedule_hero_redraw)
        self._schedule_hero_redraw()

        info = ctk.CTkFrame(
            hero,
            fg_color=COLORS["forest"],
            corner_radius=CORNER_RADIUS["card"],
        )
        info.pack(fill="x")
        self._hero_heading = ctk.CTkLabel(
            info,
            text="Elevate your game.",
            text_color=COLORS["white"],
            font=font(29, "bold"),
            anchor="w",
            wraplength=700,
        )
        self._hero_heading.pack(
            fill="x",
            padx=SPACE["xl"],
            pady=(SPACE["xl"], 0),
        )
        self._hero_subtitle = ctk.CTkLabel(
            info,
            text="Understand your performance. Practice with purpose.",
            text_color=COLORS["ivory"],
            font=font(16),
            anchor="w",
            wraplength=700,
        )
        self._hero_subtitle.pack(
            fill="x",
            padx=SPACE["xl"],
            pady=(SPACE["xs"], SPACE["md"]),
        )
        info.bind("<Configure>", self._resize_hero_info)

        self._hero_stats_container = ctk.CTkFrame(info, fg_color="transparent")
        self._hero_stats_container.pack(
            fill="x",
            padx=SPACE["xl"],
            pady=(0, SPACE["xl"]),
        )
        self._hero_stat_items: list[ctk.CTkFrame] = []
        self._hero_stat_texts: list[tuple[ctk.CTkLabel, ctk.CTkLabel]] = []
        self._hero_stats_columns = 1
        for index, (label, value) in enumerate(
            zip(
                ("ROUNDS RECORDED", "MOST RECENT ROUND"),
                self._hero_stats,
                strict=True,
            )
        ):
            item = ctk.CTkFrame(self._hero_stats_container, fg_color="transparent")
            item.grid_columnconfigure(0, weight=1)
            label_widget = ctk.CTkLabel(
                item,
                text=label,
                text_color=COLORS["gold"],
                font=font(12, "bold"),
                anchor="w",
            )
            label_widget.pack(fill="x", anchor="w")
            value_widget = ctk.CTkLabel(
                item,
                text=value,
                text_color=COLORS["white"],
                font=font(21, "bold"),
                anchor="w",
            )
            value_widget.pack(fill="x", anchor="w", pady=(SPACE["xs"], 0))
            item.grid(
                row=index,
                column=0,
                sticky="w",
                pady=(0, SPACE["sm"]),
            )
            self._hero_stat_items.append(item)
            self._hero_stat_texts.append((label_widget, value_widget))
        self._hero_stats_container.bind("<Configure>", self._layout_hero_stats)

    def _resize_hero_info(self, event) -> None:
        width = event.width - 2 * SPACE["xl"]
        if width < 1:
            return
        self._hero_heading.configure(wraplength=width)
        self._hero_subtitle.configure(wraplength=width)

    def _layout_hero_stats(self, event) -> None:
        width = event.width
        columns = 2 if width >= 540 else 1
        item_width = (width - SPACE["xl"]) // 2 if columns == 2 else width
        for label, value in self._hero_stat_texts:
            label.configure(wraplength=max(1, item_width))
            value.configure(wraplength=max(1, item_width))
        if columns == self._hero_stats_columns:
            return

        self._hero_stats_columns = columns
        for column in range(2):
            self._hero_stats_container.grid_columnconfigure(
                column,
                weight=1 if columns == 1 and column == 0 else 0,
            )
        for index, item in enumerate(self._hero_stat_items):
            item.grid_forget()
            item.grid(
                row=index // columns,
                column=index % columns,
                sticky="ew" if columns == 1 else "w",
                padx=(0, SPACE["xl"]) if columns == 2 and index == 0 else (0, 0),
                pady=(0, SPACE["sm"]) if columns == 1 else (0, 0),
            )

    def _schedule_hero_redraw(self, event=None) -> None:
        if event is not None and (event.width < 1 or event.height < 1):
            return
        if self._hero_resize_after_id is not None:
            self.after_cancel(self._hero_resize_after_id)
        self._hero_resize_after_id = self.after(90, self._render_hero)

    def _render_hero(self) -> None:
        self._hero_resize_after_id = None
        width = self._hero_canvas.winfo_width()
        height = self._hero_canvas.winfo_height()
        if width < 1 or height < 1:
            return

        if self._hero_source_image is None:
            image = render_golf_fallback(
                (width, height),
                COLORS["forest"],
                CORNER_RADIUS["card"],
            )
        else:
            image = render_golf_header(
                self._hero_source_image,
                (width, height),
                CORNER_RADIUS["card"],
            )
        self._hero_photo = ImageTk.PhotoImage(image, master=self)
        self._hero_canvas.delete("all")
        self._hero_canvas.create_image(
            0,
            0,
            image=self._hero_photo,
            anchor="nw",
        )

    def _score_history(self, observations: list[dict[str, Any]]) -> None:
        card = ctk.CTkFrame(
            self.content,
            fg_color=COLORS["white"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=CORNER_RADIUS["card"],
        )
        card.pack(fill="x", padx=6, pady=(0, SPACE["md"]))
        ctk.CTkLabel(
            card,
            text="Scoring history",
            text_color=COLORS["forest"],
            font=font(FONT_SIZES["card_title"], "bold"),
            anchor="w",
        ).pack(fill="x", padx=SPACE["md"], pady=(SPACE["md"], 0))
        ctk.CTkLabel(
            card,
            text=(
                f"Normalized score per hole · {len(observations):,} rounds with scores. "
                "First-to-last is separate from the formal trend analysis."
            ),
            text_color=COLORS["muted"],
            font=font(FONT_SIZES["caption"]),
            anchor="w",
        ).pack(fill="x", padx=SPACE["md"], pady=(2, 0))
        canvas = tk.Canvas(
            card,
            height=210,
            background=COLORS["white"],
            highlightthickness=0,
        )
        canvas.pack(fill="x", expand=True, padx=SPACE["sm"], pady=SPACE["sm"])
        canvas.bind(
            "<Configure>",
            lambda _, target=canvas, data=observations: self._draw_score_history(target, data),
        )
        self._draw_score_history(canvas, observations)
        if len(observations) > 1:
            change = observations[0]["value"] - observations[-1]["value"]
            if change > 0:
                message = f"First-to-last: improved by {change:.1f} strokes/hole"
            elif change < 0:
                message = f"First-to-last: increased by {abs(change):.1f} strokes/hole"
            else:
                message = "First-to-last: unchanged"
            ctk.CTkLabel(
                card,
                text=message,
                text_color=COLORS["fairway"] if change >= 0 else COLORS["warning"],
                font=font(FONT_SIZES["caption"], "bold"),
                anchor="w",
            ).pack(fill="x", padx=SPACE["md"], pady=(0, SPACE["sm"]))

    @staticmethod
    def _draw_score_history(canvas: tk.Canvas, observations: list[dict[str, Any]]) -> None:
        draw_time_series_chart(canvas, observations, "strokes/hole")

    def _performance_breakdown(self, metrics: dict[str, dict[str, Any]]) -> None:
        self._section_heading(self.content, "Performance breakdown")
        card = ctk.CTkFrame(
            self.content,
            fg_color=COLORS["white"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=CORNER_RADIUS["card"],
        )
        card.pack(fill="x", padx=6, pady=(0, SPACE["md"]))
        for label, key in (
            ("Fairway accuracy", "fairway_accuracy_pct"),
            ("Greens in regulation", "gir_pct"),
            ("Up-and-down success", "up_and_down_pct"),
            ("Sand-save success", "sand_save_pct"),
        ):
            metric = metrics[key]
            row = ctk.CTkFrame(card, fg_color="transparent")
            row.pack(fill="x", padx=SPACE["md"], pady=SPACE["xs"])
            row.grid_columnconfigure(1, weight=1)
            ctk.CTkLabel(
                row,
                text=label,
                width=170,
                anchor="w",
                text_color=COLORS["charcoal"],
                font=font(FONT_SIZES["caption"]),
            ).grid(row=0, column=0, sticky="w")
            bar = ctk.CTkProgressBar(
                row,
                height=9,
                progress_color=COLORS["fairway"],
                fg_color=COLORS["sage"],
            )
            bar.grid(row=0, column=1, sticky="ew", padx=SPACE["sm"])
            value = metric["value"]
            bar.set(max(0.0, min(1.0, value / 100)) if value is not None else 0)
            ctk.CTkLabel(
                row,
                text="N/A" if value is None else f"{value:.1f}%",
                width=64,
                anchor="e",
                text_color=COLORS["forest"] if value is not None else COLORS["muted"],
                font=font(FONT_SIZES["caption"], "bold"),
            ).grid(row=0, column=2, sticky="e")
            ctk.CTkLabel(
                row,
                text=sample_text(metric),
                text_color=COLORS["muted"],
                font=font(FONT_SIZES["caption"]),
            ).grid(row=1, column=1, sticky="w", padx=SPACE["sm"], pady=(0, 2))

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
        value = metric.get("value")
        value_text = "N/A" if value is None else (
            f"{value:,.0f}" if count else f"{value:,.1f}"
        )
        unit = "" if value is None else metric.get("unit", "")
        ctk.CTkLabel(
            card,
            text=value_text,
            text_color=COLORS["forest"],
            font=font(FONT_SIZES["kpi"], "bold"),
            anchor="w",
        ).pack(fill="x", padx=SPACE["lg"], pady=(0, SPACE["xs"]))
        ctk.CTkLabel(
            card,
            text=unit,
            text_color=COLORS["charcoal"],
            font=font(FONT_SIZES["caption"]),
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

    def _empty_state(self) -> None:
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
            row = ctk.CTkFrame(card, fg_color=COLORS["white"])
            row.pack(fill="x", padx=SPACE["md"], pady=SPACE["xs"])
            ctk.CTkLabel(
                row,
                text=format_round_date(round_record["round_date"]),
                text_color=COLORS["forest"],
                font=font(FONT_SIZES["body"], "bold"),
                width=100,
                anchor="w",
            ).pack(side="left", padx=(SPACE["xs"], SPACE["md"]), pady=SPACE["sm"])
            summary_label = ctk.CTkLabel(
                row,
                text=recent_round_summary(round_record),
                text_color=COLORS["charcoal"],
                anchor="w",
                justify="left",
                wraplength=480,
            )
            summary_label.pack(side="left", fill="x", expand=True, pady=SPACE["sm"])
            row.bind(
                "<Configure>",
                lambda event, label=summary_label: label.configure(
                    wraplength=recent_round_summary_wraplength(event.width)
                ),
                add="+",
            )

    def _coach_preview(self, recommendations: dict[str, Any]) -> None:
        self._section_heading(self.content, "Practice focus")
        card = ctk.CTkFrame(
            self.content,
            fg_color=COLORS["white"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=CORNER_RADIUS["card"],
        )
        card.pack(fill="x", padx=6, pady=(0, SPACE["xl"]))
        triggered = recommendations["recommendations"]
        ctk.CTkLabel(
            card,
            text=f"{len(triggered)} {'category' if len(triggered) == 1 else 'categories'} receiving practice recommendations",
            text_color=COLORS["forest"],
            font=font(FONT_SIZES["body"], "bold"),
            anchor="w",
        ).pack(fill="x", padx=SPACE["lg"], pady=(SPACE["md"], SPACE["xs"]))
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
            ).pack(anchor="w", padx=SPACE["lg"], pady=SPACE["xs"])
        else:
            ctk.CTkLabel(
                card,
                text=" · ".join(item["label"] for item in triggered),
                text_color=COLORS["charcoal"],
                anchor="w",
                justify="left",
                wraplength=720,
                font=font(FONT_SIZES["body"]),
            ).pack(fill="x", padx=SPACE["lg"], pady=(0, SPACE["sm"]))
        ctk.CTkButton(
            card,
            text="View Practice Recommendations",
            command=lambda: self.winfo_toplevel().show_screen(ImprovementCoachScreen),
            fg_color=COLORS["forest"],
            hover_color=COLORS["fairway"],
            text_color=COLORS["white"],
            corner_radius=CORNER_RADIUS["control"],
            font=font(FONT_SIZES["caption"], "bold"),
        ).pack(anchor="e", padx=SPACE["lg"], pady=(SPACE["xs"], SPACE["md"]))

    def _next_round_focus_preview(
        self,
        focus_points: list[dict[str, Any]],
        has_insufficient_data: bool,
    ) -> None:
        self._section_heading(self.content, "Next Round Focus")
        card = ctk.CTkFrame(
            self.content,
            fg_color=COLORS["white"],
            border_color=COLORS["gold"],
            border_width=1,
            corner_radius=CORNER_RADIUS["card"],
        )
        card.pack(fill="x", padx=6, pady=(0, SPACE["md"]))
        if focus_points:
            for focus in focus_points:
                row = ctk.CTkFrame(card, fg_color="transparent")
                row.pack(fill="x", padx=SPACE["md"], pady=SPACE["xs"])
                ctk.CTkLabel(
                    row,
                    text=f"Priority {focus['priority']} · {focus['title']}",
                    text_color=COLORS["forest"],
                    font=font(FONT_SIZES["body"], "bold"),
                    anchor="w",
                    justify="left",
                    wraplength=700,
                ).pack(fill="x")
                ctk.CTkLabel(
                    row,
                    text=f"Goal: {focus['goal']}",
                    text_color=COLORS["charcoal"],
                    font=font(FONT_SIZES["caption"]),
                    anchor="w",
                    justify="left",
                    wraplength=700,
                ).pack(fill="x", pady=(2, 0))
        else:
            ctk.CTkLabel(
                card,
                text=(
                    "Record more complete round data to develop reliable focus points."
                    if has_insufficient_data
                    else "No current metric meets the Improvement Coach's focus rules; "
                    "no unsupported priority is invented."
                ),
                text_color=COLORS["muted"],
                font=font(FONT_SIZES["body"]),
                anchor="w",
                justify="left",
                wraplength=700,
            ).pack(fill="x", padx=SPACE["md"], pady=SPACE["md"])
        ctk.CTkButton(
            card,
            text="View Improvement Coach",
            command=lambda: self.winfo_toplevel().show_screen(ImprovementCoachScreen),
            fg_color=COLORS["forest"],
            hover_color=COLORS["fairway"],
            text_color=COLORS["white"],
            corner_radius=CORNER_RADIUS["control"],
            font=font(FONT_SIZES["caption"], "bold"),
        ).pack(anchor="e", padx=SPACE["md"], pady=SPACE["sm"])
