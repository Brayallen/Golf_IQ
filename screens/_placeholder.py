import customtkinter as ctk


class PlaceholderScreen(ctk.CTkFrame):
    def __init__(self, master, title: str, description: str):
        super().__init__(master, fg_color="transparent")
        ctk.CTkLabel(self, text=title, font=ctk.CTkFont(size=24, weight="bold")).pack(anchor="w", padx=24, pady=(24, 8))
        ctk.CTkLabel(self, text=description, wraplength=680, justify="left").pack(anchor="w", padx=24)
