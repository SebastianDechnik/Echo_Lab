import customtkinter as ctk

from audiofx.effects.base import Effect
from audiofx.gui import theme


class ChainList(ctk.CTkFrame):
    def __init__(self, master, on_select, on_move, on_remove):
        super().__init__(master, fg_color="transparent")
        self.on_select = on_select
        self.on_move = on_move
        self.on_remove = on_remove

    def show(self, effects: list[Effect], selected: int | None) -> None:
        for child in self.winfo_children():
            child.destroy()
        if not effects:
            empty = ctk.CTkFrame(self, fg_color=theme.CARD, corner_radius=6)
            empty.pack(fill="x")
            ctk.CTkLabel(empty, text="Łańcuch jest pusty.\nDodaj efekt lub wybierz preset.", justify="center",
                         text_color=theme.MUTED).pack(padx=10, pady=12)
            return
        for i, effect in enumerate(effects):
            self._row(i, effect, i == selected, len(effects))

    def _row(self, i: int, effect: Effect, active: bool, count: int) -> None:
        row = ctk.CTkFrame(self, fg_color=theme.SELECTED if active else theme.CARD, corner_radius=6)
        row.pack(fill="x", pady=(0, 4))
        row.grid_columnconfigure(1, weight=1)
        number = ctk.CTkLabel(row, text=str(i + 1), width=22, text_color=theme.MUTED)
        number.grid(row=0, column=0, padx=(8, 2), pady=4)
        name = ctk.CTkLabel(row, text=effect.name, anchor="w",
                            font=ctk.CTkFont(size=13, weight="bold" if active else "normal"))
        name.grid(row=0, column=1, sticky="ew")
        for widget in (row, number, name):
            widget.bind("<Button-1>", lambda _, i=i: self.on_select(i))
        buttons = [
            ("▲", lambda: self.on_move(i, -1), i > 0),
            ("▼", lambda: self.on_move(i, 1), i < count - 1),
            ("✕", lambda: self.on_remove(i), True),
        ]
        for column, (text, command, enabled) in enumerate(buttons, start=2):
            ctk.CTkButton(row, text=text, width=26, height=26, fg_color="transparent", hover_color=theme.NEUTRAL,
                          text_color=("gray20", "gray85"), text_color_disabled=("gray70", "gray35"),
                          state="normal" if enabled else "disabled", command=command).grid(
                row=0, column=column, padx=(0, 4 if column == 4 else 0)
            )
