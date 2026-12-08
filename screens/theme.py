"""Shared visual tokens and helpers for the GolfIQ desktop interface."""

from __future__ import annotations

import customtkinter as ctk


COLORS = {
    "forest": "#193D32",
    "fairway": "#48785B",
    "gold": "#C4AD78",
    "ivory": "#F7F6F0",
    "sage": "#E5EBE2",
    "charcoal": "#26332D",
    "white": "#FFFFFF",
    "muted": "#66736B",
    "border": "#D7DED5",
    "warning": "#8A5425",
    "danger": "#9A3D35",
}

FONT_FAMILY = "Avenir Next"
FONT_SIZES = {
    "page_title": 26,
    "section_title": 18,
    "card_title": 15,
    "body": 13,
    "caption": 11,
    "kpi": 28,
}
SPACE = {"xs": 4, "sm": 8, "md": 12, "lg": 18, "xl": 24}
CORNER_RADIUS = {"card": 14, "control": 9}


def font(size: int, weight: str = "normal") -> ctk.CTkFont:
    """Create consistent typography for labels and controls."""
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight)


def apply_global_theme() -> None:
    """Set the light clubhouse palette as the consistent application default."""
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("green")
