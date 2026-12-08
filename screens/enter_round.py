"""Round entry form and form-level conversion helpers."""

from __future__ import annotations

from datetime import date
import math
from typing import Any, Mapping
from uuid import uuid4
from tkinter import messagebox

import customtkinter as ctk

from database import Database, PENALTY_CATEGORIES, ValidationError


COUNT_FIELDS = {
    "gross_score", "total_putts", "zero_putt_holes", "one_putt_holes",
    "two_putt_holes", "three_plus_putt_holes", "measured_drives", "fairways_hit",
    "fairway_opportunities", "greens_in_regulation", "chip_shots",
    "up_and_down_attempts", "up_and_down_successes", "bunker_visits", "sand_saves",
    "fairways_missed_left", "fairways_missed_right", "fairways_missed_other",
    "greens_missed_left", "greens_missed_right", "greens_missed_short",
    "greens_missed_long", "greens_missed_other",
    *(f"penalty_{category}" for category in PENALTY_CATEGORIES),
}
DISTANCE_FIELDS = {
    "average_first_putt_distance_ft", "average_driving_distance_yd", "longest_drive_yd",
}
TEXT_FIELDS = {"round_date", "course_name"}
SELECT_FIELDS = {"driving_miss", "approach_miss", "ball_flight"}


def parse_round_form(values: Mapping[str, str]) -> tuple[dict[str, Any], dict[str, int] | None]:
    """Convert raw form strings, preserving blanks as None and validating input."""
    holes_raw = values.get("holes_played", "").strip()
    if holes_raw not in {"9", "18"}:
        raise ValidationError("Select 9 or 18 for holes played.")
    data: dict[str, Any] = {
        "round_date": values.get("round_date", "").strip(),
        "course_name": values.get("course_name", "").strip() or None,
        "holes_played": int(holes_raw),
    }
    if not data["round_date"]:
        raise ValidationError("Enter the round date.")
    try:
        date.fromisoformat(data["round_date"])
    except ValueError as exc:
        raise ValidationError("Enter the date in YYYY-MM-DD format.") from exc

    for field in COUNT_FIELDS:
        raw = values.get(field, "").strip()
        if not raw:
            data[field] = None
            continue
        if not raw.isdecimal():
            raise ValidationError(f"{_field_label(field)} must be a nonnegative whole number.")
        data[field] = int(raw)
    for field in DISTANCE_FIELDS:
        raw = values.get(field, "").strip()
        if not raw:
            data[field] = None
            continue
        try:
            value = float(raw)
        except ValueError as exc:
            raise ValidationError(f"{_field_label(field)} must be a nonnegative distance.") from exc
        if not math.isfinite(value) or value < 0:
            raise ValidationError(f"{_field_label(field)} must be a finite, nonnegative distance.")
        data[field] = value
    for field in SELECT_FIELDS:
        selected = values.get(field, "").strip()
        data[field] = selected or None

    penalties_raw = {category: values.get(f"penalty_{category}", "").strip() for category in PENALTY_CATEGORIES}
    entered = [bool(value) for value in penalties_raw.values()]
    if any(entered) and not all(entered):
        missing = [category.replace("_", " ") for category, value in penalties_raw.items() if not value]
        raise ValidationError("Enter penalty strokes for every cause, using zero for none. Missing: " + ", ".join(missing) + ".")
    penalties = None
    if all(entered):
        penalties = {category: int(penalties_raw[category]) for category in PENALTY_CATEGORIES}
    for category in PENALTY_CATEGORIES:
        data.pop(f"penalty_{category}", None)

    # The database owns the canonical logical checks so forms and other callers
    # receive identical bounds and paired-field validation.
    from database.database import _validate_round

    clean = _validate_round(data)
    return clean, penalties


def _field_label(field: str) -> str:
    labels = {
        "gross_score": "Gross score (strokes)", "total_putts": "Total putts",
        "zero_putt_holes": "Zero-putt holes", "one_putt_holes": "One-putt holes",
        "two_putt_holes": "Two-putt holes", "three_plus_putt_holes": "Three-or-more-putt holes",
        "average_first_putt_distance_ft": "Average first-putt distance (ft)",
        "average_driving_distance_yd": "Average driving distance (yd)",
        "measured_drives": "Measured drives", "longest_drive_yd": "Longest drive (yd)",
        "fairways_hit": "Fairways hit", "fairway_opportunities": "Fairway opportunities",
        "greens_in_regulation": "Greens in regulation", "chip_shots": "Chip shots",
        "up_and_down_attempts": "Up-and-down attempts", "up_and_down_successes": "Up-and-down successes",
        "bunker_visits": "Bunker visits", "sand_saves": "Sand saves",
        "fairways_missed_left": "Fairways missed left",
        "fairways_missed_right": "Fairways missed right",
        "fairways_missed_other": "Fairways missed other",
        "greens_missed_left": "Greens missed left",
        "greens_missed_right": "Greens missed right",
        "greens_missed_short": "Greens missed short",
        "greens_missed_long": "Greens missed long",
        "greens_missed_other": "Greens missed other",
    }
    if field.startswith("penalty_"):
        return f"Penalty strokes ({field.removeprefix('penalty_').replace('_', ' ')})"
    return labels.get(field, field.replace("_", " ").capitalize())


class EnterRoundScreen(ctk.CTkFrame):
    """Scrollable categorized round-entry form backed by the shared database API."""

    def __init__(self, master, database: Database | None = None):
        super().__init__(master, fg_color="transparent")
        self.database = database or Database()
        self._owns_database = database is None
        self.variables: dict[str, ctk.StringVar] = {}
        self._editing_id: str | None = None
        self._operation_id = str(uuid4())

        ctk.CTkLabel(self, text="Enter New Round", font=ctk.CTkFont(size=24, weight="bold")).pack(anchor="w", padx=24, pady=(20, 8))
        self.view_selector = ctk.CTkSegmentedButton(
            self, values=["New Round", "Round History"], command=self._switch_view
        )
        self.view_selector.pack(anchor="w", padx=24, pady=(0, 8))
        self.view_selector.set("New Round")

        self.form_view = ctk.CTkFrame(self, fg_color="transparent")
        self.history_view = ctk.CTkFrame(self, fg_color="transparent")
        self.form_view.pack(fill="both", expand=True)
        body = ctk.CTkScrollableFrame(self.form_view, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=16)

        self._section(body, "Round Information")
        self._entry(body, "Round date (YYYY-MM-DD)", "round_date")
        self._entry(body, "Golf course name (optional)", "course_name")
        self._option(body, "Holes played (required)", "holes_played", ("", "9", "18"))
        self._entry(body, "Gross score (strokes)", "gross_score")

        self._section(body, "Putting Statistics")
        self._entry(body, "Total putts", "total_putts")
        self._entry(body, "Zero-putt holes", "zero_putt_holes")
        self._entry(body, "One-putt holes", "one_putt_holes")
        self._entry(body, "Two-putt holes", "two_putt_holes")
        self._entry(body, "Three-or-more-putt holes", "three_plus_putt_holes")
        self._entry(body, "Average first-putt distance (ft)", "average_first_putt_distance_ft")

        self._section(body, "Driving Statistics")
        self._entry(body, "Average driving distance (yd)", "average_driving_distance_yd")
        self._entry(body, "Measured drives", "measured_drives")
        self._entry(body, "Longest drive (yd)", "longest_drive_yd")
        self._entry(body, "Fairways hit", "fairways_hit")
        self._entry(body, "Fairway opportunities", "fairway_opportunities")
        self._option(body, "Most common driving miss", "driving_miss", ("", "left", "right", "short"))
        ctk.CTkLabel(
            body,
            text="Optional fairway miss breakdown; a complete breakdown must total missed fairways.",
            anchor="w",
            wraplength=680,
        ).pack(fill="x", padx=8, pady=(8, 2))
        self._entry(body, "Fairways missed left", "fairways_missed_left")
        self._entry(body, "Fairways missed right", "fairways_missed_right")
        self._entry(body, "Fairways missed other", "fairways_missed_other")

        self._section(body, "Iron and Approach Statistics")
        self._entry(body, "Greens in regulation", "greens_in_regulation")
        self._option(body, "Common approach miss", "approach_miss", ("", "left", "right", "short", "long"))
        ctk.CTkLabel(
            body,
            text="Optional green miss breakdown; a complete breakdown must total missed greens.",
            anchor="w",
            wraplength=680,
        ).pack(fill="x", padx=8, pady=(8, 2))
        self._entry(body, "Greens missed left", "greens_missed_left")
        self._entry(body, "Greens missed right", "greens_missed_right")
        self._entry(body, "Greens missed short", "greens_missed_short")
        self._entry(body, "Greens missed long", "greens_missed_long")
        self._entry(body, "Greens missed other", "greens_missed_other")
        self._option(
            body,
            "Typical ball flight (optional)",
            "ball_flight",
            ("", "straight", "push", "pull", "slice", "hook", "fade", "draw"),
        )

        self._section(body, "Short-Game Statistics")
        self._entry(body, "Chip shots", "chip_shots")
        self._entry(body, "Up-and-down attempts", "up_and_down_attempts")
        self._entry(body, "Up-and-down successes", "up_and_down_successes")
        self._entry(body, "Bunker visits", "bunker_visits")
        self._entry(body, "Sand saves", "sand_saves")

        self._section(body, "Penalties")
        ctk.CTkLabel(body, text="Enter every cause if recording penalties; use zero for a confirmed none.", anchor="w").pack(fill="x", padx=8, pady=(0, 6))
        for category, label in (("water", "Water penalty strokes"), ("out_of_bounds", "Out-of-bounds penalty strokes"), ("lost_ball", "Lost-ball penalty strokes"), ("other", "Other penalty strokes")):
            self._entry(body, label, f"penalty_{category}")

        footer = ctk.CTkFrame(self.form_view, fg_color="transparent")
        self.form_footer = footer
        footer.pack(fill="x", padx=24, pady=12)
        self.message = ctk.CTkLabel(footer, text="", anchor="w", justify="left", wraplength=620)
        self.message.pack(side="left", fill="x", expand=True, padx=(0, 12))
        self.cancel_button = ctk.CTkButton(footer, text="Cancel Edit", command=self.cancel_edit)
        self.save_button = ctk.CTkButton(footer, text="Save Round", command=self.save)
        self.cancel_button.pack(side="right", padx=(8, 0))
        self.cancel_button.pack_forget()
        self.save_button.pack(side="right")

        self._build_history()

    def _section(self, parent, title: str) -> None:
        ctk.CTkLabel(parent, text=title, font=ctk.CTkFont(size=18, weight="bold"), anchor="w").pack(fill="x", padx=8, pady=(18, 8))

    def _entry(self, parent, label: str, field: str) -> None:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=8, pady=3)
        row.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(row, text=label, anchor="w").grid(row=0, column=0, sticky="w", padx=(0, 16), pady=5)
        variable = ctk.StringVar(value="")
        self.variables[field] = variable
        ctk.CTkEntry(row, textvariable=variable).grid(row=0, column=1, sticky="ew", pady=3)

    def _option(self, parent, label: str, field: str, options: tuple[str, ...]) -> None:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=8, pady=3)
        row.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(row, text=label, anchor="w").grid(row=0, column=0, sticky="w", padx=(0, 16), pady=5)
        variable = ctk.StringVar(value="")
        self.variables[field] = variable
        ctk.CTkOptionMenu(row, variable=variable, values=options[1:]).grid(row=0, column=1, sticky="w", pady=3)
        variable.set("")

    def save(self) -> None:
        values = {field: variable.get() for field, variable in self.variables.items()}
        try:
            data, penalties = parse_round_form(values)
            if self._editing_id is None:
                self.database.save_round(data, penalties, round_id=self._operation_id)
            else:
                self.database.update_round(
                    self._editing_id,
                    data,
                    penalties,
                    clear_penalties=penalties is None,
                )
        except (ValidationError, ValueError) as exc:
            self.message.configure(text=f"Round not saved: {exc}", text_color="#d9534f")
            return
        except Exception as exc:
            self.message.configure(text=f"Unable to save round: {exc}", text_color="#d9534f")
            return
        self.message.configure(text="Round saved successfully.", text_color="#2e8b57")
        self._editing_id = None
        self._operation_id = str(uuid4())
        self.save_button.configure(text="Save Round")
        self.cancel_button.pack_forget()
        for variable in self.variables.values():
            variable.set("")
        self._refresh_history()

    def _switch_view(self, selected: str) -> None:
        if selected == "Round History":
            self.form_view.pack_forget()
            self.history_view.pack(fill="both", expand=True, padx=16)
            self._refresh_history()
        else:
            self.history_view.pack_forget()
            self.form_view.pack(fill="both", expand=True)

    def _build_history(self) -> None:
        header = ctk.CTkFrame(self.history_view, fg_color="transparent")
        header.pack(fill="x", padx=8, pady=(12, 6))
        ctk.CTkLabel(header, text="Saved Rounds", font=ctk.CTkFont(size=18, weight="bold")).pack(side="left")
        ctk.CTkButton(header, text="Back Up Database", command=self._backup_database).pack(side="right")
        self.history_list = ctk.CTkScrollableFrame(self.history_view, fg_color="transparent")
        self.history_list.pack(fill="both", expand=True)

    def _refresh_history(self) -> None:
        for child in self.history_list.winfo_children():
            child.destroy()
        rounds = self.database.list_rounds()
        if not rounds:
            ctk.CTkLabel(self.history_list, text="No rounds saved yet. Save a round to see it here.").pack(anchor="w", padx=12, pady=12)
            return
        for round_data in rounds:
            card = ctk.CTkFrame(self.history_list)
            card.pack(fill="x", padx=6, pady=5)
            course = f" · {round_data['course_name']}" if round_data["course_name"] else ""
            summary = f"{round_data['round_date']}{course} · {round_data['holes_played']} holes · {round_data['gross_score']} strokes"
            ctk.CTkLabel(card, text=summary, anchor="w").pack(side="left", fill="x", expand=True, padx=12, pady=10)
            ctk.CTkButton(card, text="Edit", width=72, command=lambda item=round_data: self._load_round(item)).pack(side="right", padx=(4, 8), pady=6)
            ctk.CTkButton(card, text="Delete", width=72, fg_color="#a83232", hover_color="#842626", command=lambda rid=round_data["id"]: self._delete_round(rid)).pack(side="right", padx=4, pady=6)

    def _load_round(self, round_data: dict[str, Any]) -> None:
        self._editing_id = round_data["id"]
        for field, variable in self.variables.items():
            if field.startswith("penalty_"):
                value = round_data["penalties"].get(field.removeprefix("penalty_"))
            else:
                value = round_data.get(field)
            variable.set("" if value is None else str(value))
        self.save_button.configure(text="Update Round")
        self.cancel_button.pack(side="right", padx=(8, 0))
        self.message.configure(text=f"Editing round from {round_data['round_date']}.", text_color="#d6a84f")
        self.view_selector.set("New Round")
        self._switch_view("New Round")

    def cancel_edit(self) -> None:
        self._editing_id = None
        for variable in self.variables.values():
            variable.set("")
        self.save_button.configure(text="Save Round")
        self.cancel_button.pack_forget()
        self.message.configure(text="Edit cancelled.", text_color="gray70")

    def _delete_round(self, round_id: str) -> None:
        if not messagebox.askyesno("Delete round", "Delete this saved round and its penalty details? This action cannot be undone.", parent=self):
            return
        try:
            deleted = self.database.delete_round(round_id)
        except Exception as exc:
            messagebox.showerror("Delete failed", f"The round could not be deleted: {exc}", parent=self)
            return
        if deleted:
            if self._editing_id == round_id:
                self.cancel_edit()
            self._refresh_history()

    def _backup_database(self) -> None:
        from tkinter import filedialog

        path = filedialog.asksaveasfilename(
            parent=self,
            title="Back Up GolfIQ Database",
            defaultextension=".db",
            filetypes=[("SQLite database", "*.db"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            self.database.backup_to(path)
        except Exception as exc:
            messagebox.showerror("Backup failed", f"The database backup was not completed: {exc}", parent=self)
            return
        messagebox.showinfo("Backup complete", "The database backup was verified and saved.", parent=self)

    def destroy(self):
        if self._owns_database:
            self.database.close()
        super().destroy()
