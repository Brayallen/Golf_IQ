"""Shared visual tokens and helpers for the GolfIQ desktop interface."""

from __future__ import annotations

import sys
import tkinter as tk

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


_CUSTOMTKINTER_GLOBAL_SCROLL_BINDINGS = {
    "<MouseWheel>",
    "<Button-4>",
    "<Button-5>",
    "<KeyPress-Shift_L>",
    "<KeyPress-Shift_R>",
    "<KeyRelease-Shift_L>",
    "<KeyRelease-Shift_R>",
}


class ScrollableFrame(ctk.CTkScrollableFrame):
    """Scrollable frame that uses the application's single wheel-event router."""

    def bind_all(self, sequence=None, func=None, add=None):
        if sequence in _CUSTOMTKINTER_GLOBAL_SCROLL_BINDINGS:
            return ""
        return super().bind_all(sequence, func, add)


def wheel_scroll_units(
    *,
    platform: str,
    delta: int = 0,
    button: int | None = None,
) -> int:
    """Translate platform wheel events to a small, bounded canvas scroll."""
    if button == 4:
        return -1
    if button == 5:
        return 1
    if not delta:
        return 0
    if platform == "darwin":
        magnitude = min(3, max(1, round(abs(delta))))
    else:
        magnitude = min(3, max(1, round(abs(delta) / 120 * 3)))
    return -magnitude if delta > 0 else magnitude


def _belongs_to(widget, ancestor) -> bool:
    current = widget
    while current is not None:
        if current is ancestor:
            return True
        current = getattr(current, "master", None)
    return False


def _scroll_target(root, event):
    widget = event.widget
    try:
        if str(widget.winfo_toplevel()) != str(root):
            return None
    except (AttributeError, tk.TclError):
        return None

    screen = getattr(root, "current_screen", None)
    if screen is None:
        return None

    current = widget
    while current is not None:
        if isinstance(current, (ctk.CTkScrollbar, ctk.CTkTextbox)):
            return None
        if isinstance(current, ScrollableFrame):
            try:
                if current.winfo_ismapped() and _belongs_to(current, screen):
                    return current
            except tk.TclError:
                return None
            return None
        current = getattr(current, "master", None)
    return None


def install_scroll_wheel_support(root) -> None:
    """Install one wheel router that only scrolls the active page's container."""
    if getattr(root, "_golfiq_scroll_wheel_installed", False):
        return
    root._golfiq_scroll_wheel_installed = True

    def scroll(event):
        target = _scroll_target(root, event)
        if target is None:
            return None
        units = wheel_scroll_units(
            platform=sys.platform,
            delta=getattr(event, "delta", 0),
            button=getattr(event, "num", None),
        )
        if units:
            target._parent_canvas.yview_scroll(units, "units")
        return "break"

    for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
        root.bind_all(sequence, scroll, add="+")
