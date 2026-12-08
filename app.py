"""GolfIQ desktop application entry point."""

import customtkinter as ctk

from database import Database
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
        super().__init__()
        self.database = Database()
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.title("GolfIQ")
        self.geometry("1000x680")
        self.minsize(760, 520)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        nav = ctk.CTkFrame(self, corner_radius=0, width=220)
        nav.grid(row=0, column=0, sticky="nsew")
        nav.grid_propagate(False)
        ctk.CTkLabel(nav, text="GolfIQ", font=ctk.CTkFont(size=26, weight="bold")).pack(padx=20, pady=(24, 20))
        self.content = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.content.grid(row=0, column=1, sticky="nsew")
        self.current_screen = None
        for name, screen_type in self.SCREENS.items():
            ctk.CTkButton(nav, text=name, anchor="w", command=lambda cls=screen_type: self.show_screen(cls)).pack(fill="x", padx=12, pady=5)
        self.show_screen(DashboardScreen)

    def show_screen(self, screen_type):
        if self.current_screen is not None:
            self.current_screen.destroy()
        if screen_type is EnterRoundScreen:
            self.current_screen = screen_type(self.content, self.database)
        else:
            self.current_screen = screen_type(self.content)
        self.current_screen.pack(fill="both", expand=True)

    def close(self):
        self.database.close()
        self.destroy()


if __name__ == "__main__":
    GolfIQApp().mainloop()
