import customtkinter as ctk

ACCENT = "#1f6aa5"
ACCENT_HOVER = "#185a8c"
GREEN = "#2f9e6e"
GREEN_HOVER = "#268259"
RED = "#d1463f"
RED_HOVER = "#b03a34"
ORANGE = "#f0a04b"
NEUTRAL = "gray30"
NEUTRAL_HOVER = "gray25"
CARD = ("gray82", "gray21")
SELECTED = ("#9cc3e6", "#1f4f7a")
RECORDING_CARD = ("#f2d4d2", "#3a2221")
TRACK = ("gray70", "gray28")
MUTED = ("gray40", "gray60")
MENU_COLORS = {"fg_color": NEUTRAL, "button_color": NEUTRAL_HOVER, "button_hover_color": "gray20"}


def section_label(master, text: str) -> ctk.CTkLabel:
    return ctk.CTkLabel(master, text=text, font=ctk.CTkFont(size=11, weight="bold"), text_color=MUTED)
