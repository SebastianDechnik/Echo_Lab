import tkinter as tk

import customtkinter as ctk

ACCENT = "#1f6aa5"
ACCENT_HOVER = "#185a8c"
GREEN = "#2f9e6e"
GREEN_HOVER = "#268259"
RED = "#d1463f"
RED_HOVER = "#b03a34"
ORANGE = "#d9822b"
ORANGE_HOVER = "#b86d22"
NEUTRAL = "gray30"
NEUTRAL_HOVER = "gray25"
CARD = ("gray82", "gray21")
SELECTED = ("#9cc3e6", "#1f4f7a")
RECORDING_CARD = ("#f2d4d2", "#3a2221")
TRACK = ("gray70", "gray28")
MUTED = ("gray40", "gray60")
MENU_COLORS = {"fg_color": NEUTRAL, "button_color": NEUTRAL_HOVER, "button_hover_color": "gray20"}
LOGO_SIZE = 38
LOGO_BARS = (0.35, 0.7, 1.0, 0.55, 0.8)
LOGO_BAR_STEP = 6
LOGO_BAR_WIDTH = 4
LOGO_HEIGHT = 22


def logo(master) -> ctk.CTkFrame:
    tile = ctk.CTkFrame(master, width=LOGO_SIZE, height=LOGO_SIZE, corner_radius=10, fg_color=ACCENT)
    width = LOGO_BAR_STEP * (len(LOGO_BARS) - 1) + LOGO_BAR_WIDTH
    canvas = tk.Canvas(tile, width=width, height=LOGO_HEIGHT, bg=ACCENT, highlightthickness=0, borderwidth=0)
    middle = LOGO_HEIGHT / 2
    for i, height in enumerate(LOGO_BARS):
        x = LOGO_BAR_WIDTH / 2 + i * LOGO_BAR_STEP
        half = max(1.0, height * (LOGO_HEIGHT - LOGO_BAR_WIDTH) / 2)
        canvas.create_line(x, middle - half, x, middle + half, fill="white", width=LOGO_BAR_WIDTH, capstyle="round")
    canvas.place(relx=0.5, rely=0.5, anchor="center")
    return tile


def section_label(master, text: str) -> ctk.CTkLabel:
    return ctk.CTkLabel(master, text=text, font=ctk.CTkFont(size=11, weight="bold"), text_color=MUTED)
