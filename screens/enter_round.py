"""Round entry form and form-level conversion helpers."""

from __future__ import annotations

import math
from typing import Any, Mapping
from uuid import uuid4
from tkinter import messagebox

import customtkinter as ctk

from database import Database, PENALTY_CATEGORIES, ValidationError
from screens.date_format import format_round_date, parse_round_date, today_round_date
from screens.theme import COLORS, CORNER_RADIUS, FONT_SIZES, SPACE, ScrollableFrame, font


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
        data["round_date"] = parse_round_date(data["round_date"])
    except ValueError as exc:
        raise ValidationError("Enter a valid date in MM/DD/YY format.") from exc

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
        super().__init__(master, fg_color=COLORS["ivory"])
        self.database = database or Database()
        self._owns_database = database is None
        self.variables: dict[str, ctk.StringVar] = {}
        self._editing_id: str | None = None
        self._operation_id = str(uuid4())
        self._section_grid = None
        self._section_cell_index = 0

        ctk.CTkLabel(
            self,
            text="Enter New Round",
            text_color=COLORS["forest"],
            font=font(FONT_SIZES["page_title"], "bold"),
        ).pack(anchor="w", padx=SPACE["xl"], pady=(SPACE["xl"], SPACE["xs"]))
        ctk.CTkLabel(
            self,
            text="Required fields are marked · other statistics are optional and can be added over time.",
            text_color=COLORS["muted"],
            anchor="w",
            wraplength=760,
            font=font(FONT_SIZES["body"]),
        ).pack(anchor="w", padx=SPACE["xl"], pady=(0, SPACE["sm"]))
        self._selected_round_view = "New Round"
        self._hovered_round_view: str | None = None
        self._round_view_hover_generation = 0
        self._view_selector_buttons: dict[str, ctk.CTkButton] = {}
        self.view_selector = ctk.CTkFrame(
            self,
            fg_color=COLORS["sage"],
            corner_radius=CORNER_RADIUS["control"],
            border_width=0,
        )
        self.view_selector.pack(anchor="w", padx=SPACE["xl"], pady=(0, SPACE["sm"]))
        for column, value in enumerate(("New Round", "Round History")):
            self.view_selector.grid_columnconfigure(
                column,
                weight=1,
                uniform="round_view_tabs",
            )
            button = ctk.CTkButton(
                self.view_selector,
                text=value,
                command=lambda selected=value: self._switch_view(selected),
                width=156,
                height=38,
                fg_color=COLORS["sage"],
                text_color=COLORS["forest"],
                hover=False,
                corner_radius=CORNER_RADIUS["control"],
                border_width=0,
                font=font(FONT_SIZES["body"], "bold"),
            )
            button.grid(
                row=0,
                column=column,
                sticky="ew",
                padx=(2, 1) if column == 0 else (1, 2),
                pady=2,
            )
            button.bind(
                "<Enter>",
                lambda event, tab=value: self._on_round_view_enter(event, tab),
                add="+",
            )
            button.bind(
                "<Leave>",
                lambda event, tab=value: self._on_round_view_leave(event, tab),
                add="+",
            )
            self._view_selector_buttons[value] = button
        self._style_round_view_buttons()

        self.form_view = ctk.CTkFrame(self, fg_color="transparent")
        self.history_view = ctk.CTkFrame(self, fg_color="transparent")
        self.form_view.pack(fill="both", expand=True)
        body = ScrollableFrame(
            self.form_view,
            fg_color="transparent",
            scrollbar_button_color=COLORS["fairway"],
            scrollbar_button_hover_color=COLORS["forest"],
        )
        body.pack(fill="both", expand=True, padx=SPACE["md"])

        self._section(body, "Round Information")
        self._entry("Round date · required", "round_date")
        self._helper("Use MM/DD/YY. Two-digit years map to 2000-2099.")
        self._entry("Golf course name · optional", "course_name")
        self._option("Holes played · required", "holes_played", ("", "9", "18"))
        self._entry("Gross score (strokes) · required", "gross_score")

        self._section(body, "Putting Statistics")
        self._entry("Total putts", "total_putts")
        self._entry("Zero-putt holes", "zero_putt_holes")
        self._entry("One-putt holes", "one_putt_holes")
        self._entry("Two-putt holes", "two_putt_holes")
        self._entry("Three-or-more-putt holes", "three_plus_putt_holes")
        self._entry("Average first-putt distance (ft)", "average_first_putt_distance_ft")

        self._section(body, "Driving Statistics")
        self._entry("Average driving distance (yd)", "average_driving_distance_yd")
        self._entry("Measured drives", "measured_drives")
        self._helper("Measured drives is the number of drives included in that round's average.")
        self._entry("Longest drive (yd)", "longest_drive_yd")
        self._entry("Fairways hit", "fairways_hit")
        self._entry("Fairway opportunities", "fairway_opportunities")
        self._helper("Fairway opportunities are par-4 and par-5 tee shots; exclude par-3 holes.")
        self._option("Most common driving miss", "driving_miss", ("", "left", "right", "short"))
        self._helper("Optional fairway miss breakdown; a complete breakdown must total missed fairways.")
        self._entry("Fairways missed left", "fairways_missed_left")
        self._entry("Fairways missed right", "fairways_missed_right")
        self._entry("Fairways missed other", "fairways_missed_other")

        self._section(body, "Iron and Approach Statistics")
        self._entry("Greens in regulation", "greens_in_regulation")
        self._option("Common approach miss", "approach_miss", ("", "left", "right", "short", "long"))
        self._helper("Optional green miss breakdown; a complete breakdown must total missed greens.")
        self._entry("Greens missed left", "greens_missed_left")
        self._entry("Greens missed right", "greens_missed_right")
        self._entry("Greens missed short", "greens_missed_short")
        self._entry("Greens missed long", "greens_missed_long")
        self._entry("Greens missed other", "greens_missed_other")
        self._option(
            "Typical ball flight (optional)",
            "ball_flight",
            ("", "straight", "push", "pull", "slice", "hook", "fade", "draw"),
        )

        self._section(body, "Short-Game Statistics")
        self._entry("Chip shots", "chip_shots")
        self._entry("Up-and-down attempts", "up_and_down_attempts")
        self._entry("Up-and-down successes", "up_and_down_successes")
        self._entry("Bunker visits", "bunker_visits")
        self._entry("Sand saves", "sand_saves")

        self._section(body, "Penalties")
        self._helper("Enter every cause if recording penalties; use zero for a confirmed none.")
        for category, label in (("water", "Water penalty strokes"), ("out_of_bounds", "Out-of-bounds penalty strokes"), ("lost_ball", "Lost-ball penalty strokes"), ("other", "Other penalty strokes")):
            self._entry(label, f"penalty_{category}")

        footer = ctk.CTkFrame(self.form_view, fg_color="transparent")
        self.form_footer = footer
        footer.pack(fill="x", padx=SPACE["xl"], pady=SPACE["md"])
        self.message = ctk.CTkLabel(
            footer,
            text="",
            anchor="w",
            justify="left",
            wraplength=620,
            text_color=COLORS["muted"],
            font=font(FONT_SIZES["body"], "bold"),
        )
        self.message.pack(side="left", fill="x", expand=True, padx=(0, 12))
        self.cancel_button = ctk.CTkButton(
            footer,
            text="Cancel Edit",
            command=self.cancel_edit,
            fg_color=COLORS["sage"],
            hover_color=COLORS["border"],
            text_color=COLORS["charcoal"],
            corner_radius=CORNER_RADIUS["control"],
            font=font(FONT_SIZES["body"], "bold"),
        )
        self.save_button = ctk.CTkButton(
            footer,
            text="Save Round",
            command=self.save,
            fg_color=COLORS["forest"],
            hover_color=COLORS["fairway"],
            text_color=COLORS["white"],
            corner_radius=CORNER_RADIUS["control"],
            font=font(FONT_SIZES["body"], "bold"),
            height=40,
        )
        self.cancel_button.pack(side="right", padx=(8, 0))
        self.cancel_button.pack_forget()
        self.save_button.pack(side="right")

        self._build_history()

    def _section(self, parent, title: str) -> None:
        card = ctk.CTkFrame(
            parent,
            fg_color=COLORS["white"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=CORNER_RADIUS["card"],
        )
        card.pack(fill="x", padx=6, pady=SPACE["sm"])
        ctk.CTkLabel(
            card,
            text=title,
            text_color=COLORS["forest"],
            font=font(FONT_SIZES["section_title"], "bold"),
            anchor="w",
        ).pack(fill="x", padx=SPACE["md"], pady=(SPACE["md"], SPACE["xs"]))
        grid = ctk.CTkFrame(card, fg_color="transparent")
        grid.pack(fill="x", padx=SPACE["sm"], pady=(0, SPACE["sm"]))
        grid.grid_columnconfigure(0, weight=1, uniform="round_fields")
        grid.grid_columnconfigure(1, weight=1, uniform="round_fields")
        self._section_grid = grid
        self._section_cell_index = 0

    def _field_row(self):
        if self._section_grid is None:
            raise RuntimeError("Round fields must be placed inside a form section.")
        row = ctk.CTkFrame(self._section_grid, fg_color="transparent")
        row_index, column = divmod(self._section_cell_index, 2)
        row.grid(row=row_index, column=column, sticky="ew", padx=SPACE["xs"], pady=SPACE["xs"])
        self._section_cell_index += 1
        return row

    def _entry(self, label: str, field: str) -> None:
        row = self._field_row()
        ctk.CTkLabel(
            row,
            text=label,
            text_color=COLORS["charcoal"],
            anchor="w",
            justify="left",
            wraplength=260,
            font=font(FONT_SIZES["caption"], "bold"),
        ).pack(fill="x", pady=(SPACE["xs"], 3))
        variable = ctk.StringVar(value="")
        if field == "round_date":
            variable.set(today_round_date())
        self.variables[field] = variable
        entry_options = {}
        if field == "round_date":
            entry_options["placeholder_text"] = "MM/DD/YY"
        ctk.CTkEntry(
            row,
            textvariable=variable,
            width=190,
            height=34,
            fg_color=COLORS["ivory"],
            border_color=COLORS["border"],
            text_color=COLORS["charcoal"],
            corner_radius=CORNER_RADIUS["control"],
            font=font(FONT_SIZES["body"]),
            **entry_options,
        ).pack(anchor="w", fill="x")

    def _option(self, label: str, field: str, options: tuple[str, ...]) -> None:
        row = self._field_row()
        ctk.CTkLabel(
            row,
            text=label,
            text_color=COLORS["charcoal"],
            anchor="w",
            justify="left",
            wraplength=260,
            font=font(FONT_SIZES["caption"], "bold"),
        ).pack(fill="x", pady=(SPACE["xs"], 3))
        variable = ctk.StringVar(value="")
        self.variables[field] = variable
        ctk.CTkOptionMenu(
            row,
            variable=variable,
            values=options[1:],
            width=190,
            height=34,
            fg_color=COLORS["forest"],
            button_color=COLORS["fairway"],
            button_hover_color=COLORS["forest"],
            text_color=COLORS["white"],
            dropdown_fg_color=COLORS["forest"],
            dropdown_hover_color=COLORS["fairway"],
            dropdown_text_color=COLORS["white"],
            corner_radius=CORNER_RADIUS["control"],
            font=font(FONT_SIZES["body"]),
        ).pack(anchor="w")
        variable.set("")

    def _helper(self, text: str) -> None:
        if self._section_grid is None:
            raise RuntimeError("Round field helpers must be placed inside a form section.")
        row_index = (self._section_cell_index + 1) // 2
        ctk.CTkLabel(
            self._section_grid,
            text=text,
            text_color=COLORS["muted"],
            anchor="w",
            justify="left",
            wraplength=640,
            font=font(FONT_SIZES["caption"]),
        ).grid(
            row=row_index,
            column=0,
            columnspan=2,
            sticky="ew",
            padx=SPACE["xs"],
            pady=(SPACE["xs"], SPACE["sm"]),
        )
        self._section_cell_index = (row_index + 1) * 2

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
            self.message.configure(text=f"Round not saved: {exc}", text_color=COLORS["danger"])
            return
        except Exception as exc:
            self.message.configure(text=f"Unable to save round: {exc}", text_color=COLORS["danger"])
            return
        self.message.configure(text="Round saved successfully.", text_color=COLORS["fairway"])
        self._editing_id = None
        self._operation_id = str(uuid4())
        self.save_button.configure(text="Save Round")
        self.cancel_button.pack_forget()
        self._reset_form_fields()
        self._refresh_history()

    def _switch_view(self, selected: str) -> None:
        self._selected_round_view = selected
        self._style_round_view_buttons()
        if selected == "Round History":
            self.form_view.pack_forget()
            self.history_view.pack(fill="both", expand=True, padx=16)
            self._refresh_history()
        else:
            self.history_view.pack_forget()
            self.form_view.pack(fill="both", expand=True)

    def _on_round_view_enter(self, event, selected: str) -> None:
        if event.widget is None:
            return
        self._round_view_hover_generation += 1
        self._hovered_round_view = selected
        self._style_round_view_buttons()

    def _on_round_view_leave(self, event, selected: str) -> None:
        if event.widget is None:
            return
        self._round_view_hover_generation += 1
        generation = self._round_view_hover_generation
        self.after_idle(self._clear_round_view_hover, selected, generation)

    def _clear_round_view_hover(self, selected: str, generation: int) -> None:
        if (
            self._round_view_hover_generation == generation
            and self._hovered_round_view == selected
        ):
            self._hovered_round_view = None
            self._style_round_view_buttons()

    def _style_round_view_buttons(self) -> None:
        for value, button in self._view_selector_buttons.items():
            if self._hovered_round_view == value:
                background = COLORS["fairway"]
                foreground = COLORS["white"]
            elif self._selected_round_view == value:
                background = COLORS["forest"]
                foreground = COLORS["white"]
            else:
                background = COLORS["sage"]
                foreground = COLORS["forest"]
            button.configure(fg_color=background, text_color=foreground)

    def _build_history(self) -> None:
        header = ctk.CTkFrame(self.history_view, fg_color="transparent")
        header.pack(fill="x", padx=SPACE["xl"], pady=(SPACE["md"], SPACE["sm"]))
        ctk.CTkLabel(
            header,
            text="Saved Rounds",
            text_color=COLORS["forest"],
            font=font(FONT_SIZES["section_title"], "bold"),
        ).pack(side="left")
        ctk.CTkButton(
            header,
            text="Back Up Database",
            command=self._backup_database,
            fg_color=COLORS["sage"],
            hover_color=COLORS["border"],
            text_color=COLORS["charcoal"],
            corner_radius=CORNER_RADIUS["control"],
            font=font(FONT_SIZES["body"], "bold"),
        ).pack(side="right")
        self.history_list = ScrollableFrame(
            self.history_view,
            fg_color="transparent",
            scrollbar_button_color=COLORS["fairway"],
            scrollbar_button_hover_color=COLORS["forest"],
        )
        self.history_list.pack(fill="both", expand=True)

    def _refresh_history(self) -> None:
        for child in self.history_list.winfo_children():
            child.destroy()
        rounds = self.database.list_rounds()
        if not rounds:
            ctk.CTkLabel(
                self.history_list,
                text="No rounds saved yet. Save a round to see it here.",
                text_color=COLORS["muted"],
                font=font(FONT_SIZES["body"]),
            ).pack(anchor="w", padx=SPACE["lg"], pady=SPACE["lg"])
            return
        for round_data in rounds:
            card = ctk.CTkFrame(
                self.history_list,
                fg_color=COLORS["white"],
                border_color=COLORS["border"],
                border_width=1,
                corner_radius=CORNER_RADIUS["card"],
            )
            card.pack(fill="x", padx=6, pady=SPACE["xs"])
            course = f" · {round_data['course_name']}" if round_data["course_name"] else ""
            summary = f"{format_round_date(round_data['round_date'])}{course} · {round_data['holes_played']} holes · {round_data['gross_score']} strokes"
            ctk.CTkLabel(
                card,
                text=summary,
                text_color=COLORS["charcoal"],
                anchor="w",
                justify="left",
                wraplength=420,
                font=font(FONT_SIZES["body"], "bold"),
            ).pack(side="left", fill="x", expand=True, padx=SPACE["md"], pady=SPACE["md"])
            ctk.CTkButton(
                card,
                text="Edit",
                width=72,
                command=lambda item=round_data: self._load_round(item),
                fg_color=COLORS["sage"],
                hover_color=COLORS["border"],
                text_color=COLORS["charcoal"],
                corner_radius=CORNER_RADIUS["control"],
                font=font(FONT_SIZES["caption"], "bold"),
            ).pack(side="right", padx=(4, SPACE["sm"]), pady=SPACE["sm"])
            ctk.CTkButton(
                card,
                text="Delete",
                width=72,
                command=lambda rid=round_data["id"]: self._delete_round(rid),
                fg_color=COLORS["danger"],
                hover_color="#7B302A",
                text_color=COLORS["white"],
                corner_radius=CORNER_RADIUS["control"],
                font=font(FONT_SIZES["caption"], "bold"),
            ).pack(side="right", padx=4, pady=SPACE["sm"])

    def _load_round(self, round_data: dict[str, Any]) -> None:
        self._editing_id = round_data["id"]
        for field, variable in self.variables.items():
            if field.startswith("penalty_"):
                value = round_data["penalties"].get(field.removeprefix("penalty_"))
            else:
                value = round_data.get(field)
            if field == "round_date" and value is not None:
                variable.set(format_round_date(str(value)))
            else:
                variable.set("" if value is None else str(value))
        self.save_button.configure(text="Update Round")
        self.cancel_button.pack(side="right", padx=(8, 0))
        self.message.configure(text=f"Editing round from {format_round_date(round_data['round_date'])}.", text_color=COLORS["warning"])
        self._switch_view("New Round")

    def cancel_edit(self) -> None:
        self._editing_id = None
        self._reset_form_fields()
        self.save_button.configure(text="Save Round")
        self.cancel_button.pack_forget()
        self.message.configure(text="Edit cancelled.", text_color=COLORS["muted"])

    def _reset_form_fields(self) -> None:
        today = today_round_date()
        for field, variable in self.variables.items():
            variable.set(today if field == "round_date" else "")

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
