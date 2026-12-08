"""Club distance profile screen and form conversion helpers."""

from __future__ import annotations

import math
import sqlite3
from collections.abc import Mapping

import customtkinter as ctk

from database import CLUB_NAMES, Database, DatabaseError, ValidationError
from screens.theme import COLORS, CORNER_RADIUS, FONT_SIZES, SPACE, ScrollableFrame, font


CLUB_GROUPS = (
    ("Woods", ("Driver", "3-wood", "5-wood")),
    ("Irons", ("3-iron", "4-iron", "5-iron", "6-iron", "7-iron", "8-iron", "9-iron")),
    ("Wedges", ("Pitching wedge", "Sand wedge", "Lob wedge")),
)


ClubDistance = tuple[float | None, float | None]


def parse_club_distances(
    values: Mapping[str, tuple[str, str]],
) -> dict[str, ClubDistance]:
    """Parse and validate the average/longest yardage pair for every club."""
    if set(values) != set(CLUB_NAMES):
        raise ValidationError("The club profile must contain every supported club.")

    parsed: dict[str, ClubDistance] = {}
    for club_name in CLUB_NAMES:
        distances: list[float | None] = []
        for label, raw in zip(("average", "longest"), values[club_name]):
            text = raw.strip()
            if not text:
                distances.append(None)
                continue
            try:
                distance = float(text)
            except ValueError as exc:
                raise ValidationError(
                    f"{club_name} {label} distance must be a nonnegative decimal in yd."
                ) from exc
            if not math.isfinite(distance) or distance < 0:
                raise ValidationError(
                    f"{club_name} {label} distance must be finite and nonnegative."
                )
            distances.append(distance)

        average, longest = distances
        if average is not None and longest is not None and longest < average:
            raise ValidationError(
                f"{club_name} longest distance cannot be shorter than its average distance."
            )
        parsed[club_name] = (average, longest)
    return parsed


def save_club_profile(
    database: Database,
    profile: Mapping[str, ClubDistance],
) -> None:
    """Persist the complete validated profile atomically using the shared API."""
    if set(profile) != set(CLUB_NAMES):
        raise ValidationError("The club profile must contain every supported club.")

    with database.transaction():
        for club_name in CLUB_NAMES:
            average, longest = profile[club_name]
            database.save_club_distance(club_name, average, longest)


def format_yards(distance: float | None) -> str:
    """Format a stored distance for display without converting missing data."""
    return "N/A" if distance is None else f"{distance:.1f} yd"


class ClubDistancesScreen(ctk.CTkFrame):
    """Editable user-maintained club profile with a side-by-side comparison."""

    def __init__(self, master, database: Database):
        super().__init__(master, fg_color=COLORS["ivory"])
        self.database = database
        self.entries: dict[str, tuple[ctk.CTkEntry, ctk.CTkEntry]] = {}

        ctk.CTkLabel(
            self,
            text="Club Distances",
            text_color=COLORS["forest"],
            font=font(FONT_SIZES["page_title"], "bold"),
        ).pack(anchor="w", padx=SPACE["xl"], pady=(SPACE["xl"], SPACE["xs"]))
        ctk.CTkLabel(
            self,
            text="Enter your own average and longest distance for each club. Distances are in yards (yd).",
            text_color=COLORS["muted"],
            anchor="w",
            wraplength=720,
            font=font(FONT_SIZES["body"]),
        ).pack(anchor="w", padx=SPACE["xl"], pady=(0, SPACE["md"]))

        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=SPACE["lg"])
        content.grid_columnconfigure(0, weight=1, uniform="club_columns")
        content.grid_columnconfigure(1, weight=1, uniform="club_columns")
        content.grid_rowconfigure(1, weight=1)

        self.input_list = ScrollableFrame(
            content,
            fg_color=COLORS["white"],
            scrollbar_button_color=COLORS["fairway"],
            scrollbar_button_hover_color=COLORS["forest"],
            corner_radius=CORNER_RADIUS["card"],
        )
        self.input_list.grid(row=1, column=0, sticky="nsew", padx=(0, 8), pady=(0, 8))
        self.chart_list = ScrollableFrame(
            content,
            fg_color=COLORS["white"],
            scrollbar_button_color=COLORS["fairway"],
            scrollbar_button_hover_color=COLORS["forest"],
            corner_radius=CORNER_RADIUS["card"],
        )
        self.chart_list.grid(row=1, column=1, sticky="nsew", padx=(8, 0), pady=(0, 8))

        for column, title in enumerate(("Edit profile", "Distance comparison")):
            ctk.CTkLabel(
                content,
                text=title,
                text_color=COLORS["forest"],
                font=font(FONT_SIZES["section_title"], "bold"),
            ).grid(row=0, column=column, sticky="w", padx=8, pady=(0, 8))

        self._build_inputs()
        self.message = ctk.CTkLabel(
            self, text="", anchor="w", justify="left", text_color=COLORS["muted"]
        )
        self.message.pack(fill="x", padx=SPACE["xl"], pady=(SPACE["xs"], SPACE["xs"]))
        ctk.CTkButton(
            self,
            text="Save Club Distances",
            command=self.save,
            fg_color=COLORS["forest"],
            hover_color=COLORS["fairway"],
            text_color=COLORS["white"],
            corner_radius=CORNER_RADIUS["control"],
            font=font(FONT_SIZES["body"], "bold"),
            height=40,
        ).pack(
            anchor="e", padx=SPACE["xl"], pady=(0, SPACE["md"])
        )
        self._load_profile()
        self._refresh_comparison()

    def _build_inputs(self) -> None:
        self.input_list.grid_columnconfigure(0, weight=1)
        self.input_list.grid_columnconfigure(1, weight=0)
        self.input_list.grid_columnconfigure(2, weight=0)
        ctk.CTkLabel(
            self.input_list,
            text="Club",
            text_color=COLORS["muted"],
            font=font(FONT_SIZES["caption"], "bold"),
            anchor="w",
        ).grid(
            row=0, column=0, sticky="ew", padx=SPACE["xs"], pady=SPACE["xs"]
        )
        ctk.CTkLabel(
            self.input_list,
            text="Average (yd)",
            text_color=COLORS["muted"],
            font=font(FONT_SIZES["caption"], "bold"),
        ).grid(
            row=0, column=1, padx=SPACE["xs"], pady=SPACE["xs"]
        )
        ctk.CTkLabel(
            self.input_list,
            text="Longest (yd)",
            text_color=COLORS["muted"],
            font=font(FONT_SIZES["caption"], "bold"),
        ).grid(
            row=0, column=2, padx=SPACE["xs"], pady=SPACE["xs"]
        )

        row = 1
        for group_name, club_names in CLUB_GROUPS:
            ctk.CTkLabel(
                self.input_list,
                text=group_name,
                text_color=COLORS["forest"],
                fg_color=COLORS["sage"],
                corner_radius=CORNER_RADIUS["control"],
                font=font(FONT_SIZES["caption"], "bold"),
                anchor="w",
            ).grid(
                row=row,
                column=0,
                columnspan=3,
                sticky="ew",
                padx=SPACE["xs"],
                pady=(SPACE["sm"], SPACE["xs"]),
            )
            row += 1
            for club_name in club_names:
                ctk.CTkLabel(
                    self.input_list,
                    text=club_name,
                    text_color=COLORS["charcoal"],
                    anchor="w",
                    font=font(FONT_SIZES["caption"]),
                ).grid(row=row, column=0, sticky="ew", padx=SPACE["xs"], pady=SPACE["xs"])
                average_entry = ctk.CTkEntry(
                    self.input_list,
                    width=78,
                    height=32,
                    fg_color=COLORS["ivory"],
                    border_color=COLORS["border"],
                    text_color=COLORS["charcoal"],
                    corner_radius=CORNER_RADIUS["control"],
                    font=font(FONT_SIZES["caption"]),
                )
                longest_entry = ctk.CTkEntry(
                    self.input_list,
                    width=78,
                    height=32,
                    fg_color=COLORS["ivory"],
                    border_color=COLORS["border"],
                    text_color=COLORS["charcoal"],
                    corner_radius=CORNER_RADIUS["control"],
                    font=font(FONT_SIZES["caption"]),
                )
                average_entry.grid(row=row, column=1, padx=SPACE["xs"], pady=SPACE["xs"])
                longest_entry.grid(row=row, column=2, padx=SPACE["xs"], pady=SPACE["xs"])
                self.entries[club_name] = (average_entry, longest_entry)
                row += 1

    def _load_profile(self) -> None:
        profile = {
            item["club_name"]: (
                item["average_distance_yd"],
                item["longest_distance_yd"],
            )
            for item in self.database.get_club_distances()
        }
        for club_name, (average_entry, longest_entry) in self.entries.items():
            average, longest = profile[club_name]
            if average is not None:
                average_entry.insert(0, str(average))
            if longest is not None:
                longest_entry.insert(0, str(longest))

    def _refresh_comparison(self) -> None:
        for widget in self.chart_list.winfo_children():
            widget.destroy()

        clubs = self.database.get_club_distances()
        recorded = [
            distance
            for club in clubs
            for distance in (
                club["average_distance_yd"],
                club["longest_distance_yd"],
            )
            if distance is not None
        ]
        maximum = max(recorded, default=0.0)
        scale_label = "Scale: 0.0 yd to " + format_yards(maximum)
        ctk.CTkLabel(
            self.chart_list,
            text=scale_label,
            text_color=COLORS["muted"],
            anchor="w",
            font=font(FONT_SIZES["caption"]),
        ).pack(
            fill="x", padx=SPACE["md"], pady=(SPACE["sm"], SPACE["md"])
        )
        if not recorded:
            ctk.CTkLabel(
                self.chart_list,
                text="No club distances recorded yet.",
                text_color=COLORS["muted"],
                anchor="w",
                wraplength=320,
                font=font(FONT_SIZES["body"]),
            ).pack(fill="x", padx=SPACE["md"], pady=SPACE["md"])

        denominator = maximum if maximum > 0 else 1.0
        for club in clubs:
            row = ctk.CTkFrame(
                self.chart_list,
                fg_color=COLORS["ivory"],
                corner_radius=CORNER_RADIUS["control"],
            )
            row.pack(fill="x", padx=SPACE["sm"], pady=SPACE["xs"])
            row.grid_columnconfigure(1, weight=1)
            ctk.CTkLabel(
                row,
                text=club["club_name"],
                text_color=COLORS["forest"],
                font=font(FONT_SIZES["caption"], "bold"),
                anchor="w",
            ).grid(
                row=0, column=0, columnspan=3, sticky="ew",
                padx=SPACE["sm"], pady=(SPACE["sm"], SPACE["xs"])
            )
            for index, (label, key) in enumerate(
                (
                    ("Average", "average_distance_yd"),
                    ("Longest", "longest_distance_yd"),
                ),
                start=1,
            ):
                distance = club[key]
                ctk.CTkLabel(
                    row,
                    text=label,
                    text_color=COLORS["muted"],
                    anchor="w",
                    width=58,
                    font=font(FONT_SIZES["caption"]),
                ).grid(
                    row=index, column=0, sticky="w", padx=(SPACE["sm"], 4), pady=2
                )
                bar = ctk.CTkProgressBar(
                    row,
                    height=9,
                    progress_color=COLORS["fairway"] if index == 1 else COLORS["gold"],
                    fg_color=COLORS["sage"],
                    corner_radius=5,
                )
                bar.grid(row=index, column=1, sticky="ew", padx=4, pady=2)
                bar.set(distance / denominator if distance is not None else 0)
                ctk.CTkLabel(
                    row,
                    text=format_yards(distance),
                    text_color=COLORS["charcoal"] if distance is not None else COLORS["muted"],
                    anchor="e",
                    width=78,
                    font=font(FONT_SIZES["caption"]),
                ).grid(row=index, column=2, sticky="e", padx=(4, SPACE["sm"]), pady=2)
            row.grid_columnconfigure(1, weight=1)

    def save(self) -> None:
        raw_values = {
            club_name: (average.get(), longest.get())
            for club_name, (average, longest) in self.entries.items()
        }
        try:
            profile = parse_club_distances(raw_values)
            save_club_profile(self.database, profile)
        except ValidationError as exc:
            self.message.configure(text=str(exc), text_color=COLORS["danger"])
            return
        except (DatabaseError, sqlite3.Error) as exc:
            self.message.configure(
                text=f"Could not save club distances: {exc}",
                text_color=COLORS["danger"],
            )
            return

        self._refresh_comparison()
        self.message.configure(
            text="Club distances saved.",
            text_color=COLORS["fairway"],
        )
