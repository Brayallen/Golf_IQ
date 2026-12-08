"""Club distance profile screen and form conversion helpers."""

from __future__ import annotations

import math
import sqlite3
from collections.abc import Mapping

import customtkinter as ctk

from database import CLUB_NAMES, Database, DatabaseError, ValidationError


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
        super().__init__(master, fg_color="transparent")
        self.database = database
        self.entries: dict[str, tuple[ctk.CTkEntry, ctk.CTkEntry]] = {}

        ctk.CTkLabel(
            self,
            text="Club Distances",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).pack(anchor="w", padx=24, pady=(20, 4))
        ctk.CTkLabel(
            self,
            text="Enter your own average and longest distance for each club. Distances are in yards (yd).",
            anchor="w",
            wraplength=720,
        ).pack(anchor="w", padx=24, pady=(0, 12))

        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=16)
        content.grid_columnconfigure(0, weight=1, uniform="club_columns")
        content.grid_columnconfigure(1, weight=1, uniform="club_columns")
        content.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            content,
            text="Edit profile",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=8, pady=(0, 8))
        ctk.CTkLabel(
            content,
            text="Distance comparison",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).grid(row=0, column=1, sticky="w", padx=8, pady=(0, 8))

        self.input_list = ctk.CTkScrollableFrame(content)
        self.input_list.grid(row=1, column=0, sticky="nsew", padx=(0, 8), pady=(0, 8))
        self.chart_list = ctk.CTkScrollableFrame(content)
        self.chart_list.grid(row=1, column=1, sticky="nsew", padx=(8, 0), pady=(0, 8))

        self._build_inputs()
        self.message = ctk.CTkLabel(self, text="", anchor="w", justify="left")
        self.message.pack(fill="x", padx=24, pady=(4, 4))
        ctk.CTkButton(self, text="Save Club Distances", command=self.save).pack(
            anchor="e", padx=24, pady=(0, 16)
        )
        self._load_profile()
        self._refresh_comparison()

    def _build_inputs(self) -> None:
        self.input_list.grid_columnconfigure(0, weight=1)
        self.input_list.grid_columnconfigure(1, weight=0)
        self.input_list.grid_columnconfigure(2, weight=0)
        ctk.CTkLabel(self.input_list, text="Club", anchor="w").grid(
            row=0, column=0, sticky="ew", padx=4, pady=4
        )
        ctk.CTkLabel(self.input_list, text="Average (yd)").grid(
            row=0, column=1, padx=4, pady=4
        )
        ctk.CTkLabel(self.input_list, text="Longest (yd)").grid(
            row=0, column=2, padx=4, pady=4
        )

        for row, club_name in enumerate(CLUB_NAMES, start=1):
            ctk.CTkLabel(self.input_list, text=club_name, anchor="w").grid(
                row=row, column=0, sticky="ew", padx=4, pady=5
            )
            average_entry = ctk.CTkEntry(self.input_list, width=88)
            longest_entry = ctk.CTkEntry(self.input_list, width=88)
            average_entry.grid(row=row, column=1, padx=4, pady=5)
            longest_entry.grid(row=row, column=2, padx=4, pady=5)
            self.entries[club_name] = (average_entry, longest_entry)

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
        ctk.CTkLabel(self.chart_list, text=scale_label, anchor="w").pack(
            fill="x", padx=8, pady=(4, 8)
        )
        if not recorded:
            ctk.CTkLabel(
                self.chart_list,
                text="No club distances recorded yet.",
                anchor="w",
                wraplength=320,
            ).pack(fill="x", padx=8, pady=8)

        denominator = maximum if maximum > 0 else 1.0
        for club in clubs:
            row = ctk.CTkFrame(self.chart_list)
            row.pack(fill="x", padx=4, pady=4)
            row.grid_columnconfigure(1, weight=1)
            ctk.CTkLabel(
                row,
                text=club["club_name"],
                font=ctk.CTkFont(weight="bold"),
                anchor="w",
            ).grid(row=0, column=0, columnspan=3, sticky="ew", padx=8, pady=(6, 2))
            for index, (label, key) in enumerate(
                (
                    ("Average", "average_distance_yd"),
                    ("Longest", "longest_distance_yd"),
                ),
                start=1,
            ):
                distance = club[key]
                ctk.CTkLabel(row, text=label, anchor="w", width=58).grid(
                    row=index, column=0, sticky="w", padx=(8, 4), pady=2
                )
                bar = ctk.CTkProgressBar(row, height=10)
                bar.grid(row=index, column=1, sticky="ew", padx=4, pady=2)
                bar.set(distance / denominator if distance is not None else 0)
                ctk.CTkLabel(
                    row, text=format_yards(distance), anchor="e", width=78
                ).grid(row=index, column=2, sticky="e", padx=(4, 8), pady=2)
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
            self.message.configure(text=str(exc), text_color=("red", "#ff7070"))
            return
        except (DatabaseError, sqlite3.Error) as exc:
            self.message.configure(
                text=f"Could not save club distances: {exc}",
                text_color=("red", "#ff7070"),
            )
            return

        self._refresh_comparison()
        self.message.configure(
            text="Club distances saved.",
            text_color=("green", "#7ccf91"),
        )
