"""GolfIQ desktop application entry point."""

import customtkinter as ctk

from database import Database, DatabaseError
from screens.theme import (
    COLORS,
    FONT_SIZES,
    SPACE,
    apply_global_theme,
    font,
    install_scroll_wheel_support,
)
from screens.club_distances import ClubDistancesScreen
from screens.dashboard import DashboardScreen
from screens.enter_round import EnterRoundScreen
from screens.improvement_coach import ImprovementCoachScreen
from screens.performance_analysis import PerformanceAnalysisScreen


class GolfIQApp(ctk.CTk):
    SCREENS = {
        "Home / Dashboard": DashboardScreen,
        "Enter New Round": EnterRoundScreen,
        "Club Distances": ClubDistancesScreen,
        "Performance Analysis": PerformanceAnalysisScreen,
        "Improvement Coach": ImprovementCoachScreen,
    }

    def __init__(self):
        apply_global_theme()
        super().__init__()
        try:
            self.database = Database()
        except DatabaseError as exc:
            self.database = None
            self.title("GolfIQ — Database unavailable")
            self.geometry("760x300")
            self.configure(fg_color=COLORS["ivory"])
            ctk.CTkLabel(
                self,
                text="GolfIQ could not open its database",
                text_color=COLORS["forest"],
                font=font(22, "bold"),
            ).pack(padx=SPACE["xl"], pady=(SPACE["xl"], SPACE["sm"]))
            ctk.CTkLabel(
                self,
                text=f"{exc}\n\nYour database was not replaced. Restore a backup or move the damaged file aside, then restart.",
                text_color=COLORS["charcoal"],
                wraplength=680,
                justify="left",
            ).pack(fill="x", padx=SPACE["xl"], pady=SPACE["sm"])
            ctk.CTkButton(
                self,
                text="Close",
                command=self.destroy,
                fg_color=COLORS["forest"],
                hover_color=COLORS["fairway"],
                text_color=COLORS["white"],
                corner_radius=10,
                font=font(FONT_SIZES["body"], "bold"),
            ).pack(pady=SPACE["lg"])
            return
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.title("GolfIQ")
        self.geometry("1180x820")
        self.minsize(900, 640)
        self.configure(fg_color=COLORS["ivory"])
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        install_scroll_wheel_support(self)

        nav = ctk.CTkFrame(self, corner_radius=0, width=232, fg_color=COLORS["forest"])
        nav.grid(row=0, column=0, sticky="nsew")
        nav.grid_propagate(False)
        brand = ctk.CTkFrame(nav, fg_color="transparent")
        brand.pack(fill="x", padx=20, pady=(26, 4))
        ctk.CTkLabel(
            brand,
            text="◉",
            text_color=COLORS["gold"],
            font=font(24, "bold"),
        ).pack(side="left", padx=(0, 9))
        ctk.CTkLabel(
            brand,
            text="GolfIQ",
            text_color=COLORS["white"],
            font=font(26, "bold"),
        ).pack(side="left")
        ctk.CTkLabel(
            nav,
            text="PERFORMANCE STUDIO",
            text_color=COLORS["gold"],
            font=font(FONT_SIZES["caption"], "bold"),
            anchor="w",
        ).pack(fill="x", padx=24, pady=(0, 30))
        ctk.CTkLabel(
            nav,
            text="YOUR GAME",
            text_color="#B9C9BE",
            font=font(FONT_SIZES["caption"], "bold"),
            anchor="w",
        ).pack(fill="x", padx=18, pady=(0, 6))
        self.content = ctk.CTkFrame(self, corner_radius=0, fg_color=COLORS["ivory"])
        self.content.grid(row=0, column=1, sticky="nsew")
        self.current_screen = None
        self.nav_buttons = {}
        for name, screen_type in self.SCREENS.items():
            button = ctk.CTkButton(
                nav,
                text=name,
                anchor="w",
                command=lambda cls=screen_type: self.show_screen(cls),
                fg_color=COLORS["forest"],
                hover_color=COLORS["fairway"],
                text_color=COLORS["white"],
                border_color=COLORS["gold"],
                border_width=0,
                corner_radius=10,
                height=44,
                font=font(FONT_SIZES["body"], "bold"),
            )
            button.pack(fill="x", padx=12, pady=4)
            self.nav_buttons[screen_type] = button
        ctk.CTkLabel(
            nav,
            text="Track  ·  Learn  ·  Improve",
            text_color="#B9C9BE",
            font=font(FONT_SIZES["caption"]),
            anchor="w",
        ).pack(side="bottom", fill="x", padx=20, pady=20)
        self.show_screen(DashboardScreen)

    def show_screen(self, screen_type):
        if self.current_screen is not None:
            self.current_screen.destroy()
        for screen, button in self.nav_buttons.items():
            active = screen is screen_type
            button.configure(
                fg_color=COLORS["fairway"] if active else COLORS["forest"],
                border_width=2 if active else 0,
                text_color=COLORS["white"],
            )
        if screen_type in (
            DashboardScreen,
            EnterRoundScreen,
            ClubDistancesScreen,
            PerformanceAnalysisScreen,
            ImprovementCoachScreen,
        ):
            self.current_screen = screen_type(self.content, self.database)
        else:
            self.current_screen = screen_type(self.content)
        self.current_screen.pack(fill="both", expand=True)

    def close(self):
        if self.database is not None:
            self.database.close()
        self.destroy()


if __name__ == "__main__":
    GolfIQApp().mainloop()
