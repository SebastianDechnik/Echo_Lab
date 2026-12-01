import tkinter as tk

import customtkinter as ctk

from audiofx.effects.base import Effect
from audiofx.gui import theme
from audiofx.gui.effect_panel import format_value

CATEGORIES = [
    ("Czas i przestrzeń", "#3b82c4", ("Delay", "Echo", "Reverb")),
    ("Modulacja", "#8e5bd0", ("Flanger", "Phaser", "Chorus", "Tremolo")),
    ("Zniekształcenie", "#d9822b", ("Distortion", "Bitcrusher")),
]
CATEGORY_COLOR = {name: color for _, color, names in CATEGORIES for name in names}
SUMMARY = {
    "delay_ms": "{} ms",
    "gain": "kopia {}",
    "feedback": "sprz. {}",
    "room_size": "pokój {}",
    "depth": "gł. {}",
    "rate_hz": "{} Hz",
    "stages": "{} filtrów",
    "drive": "×{}",
    "bits": "{} bit",
    "downsample": "↓{}×",
}
SUMMARY_PARAMS = 2
LINE = ("gray70", "gray32")
PILL = ("gray82", "gray22")
BYPASSED_BADGE = ("gray65", "gray35")
BYPASSED_TEXT = ("gray55", "gray45")
CONNECTOR_HEIGHT = 16
DRAG_THRESHOLD = 6
SCROLL_EDGE = 40
MARKER_HEIGHT = 3
HIDDEN = -10


def summary(effect: Effect) -> str:
    if not effect.enabled:
        return "pominięty"
    parts = [SUMMARY[p.name].format(format_value(p, getattr(effect, p.name)))
             for p in effect.params if p.name in SUMMARY]
    return "  ·  ".join(parts[:SUMMARY_PARAMS])


class ChainList(ctk.CTkFrame):
    def __init__(self, master, effect_classes, on_select, on_move, on_remove, on_toggle, on_add):
        super().__init__(master, fg_color="transparent")
        self.effect_classes = {cls.__name__: cls for cls in effect_classes}
        self.on_select = on_select
        self.on_move = on_move
        self.on_remove = on_remove
        self.on_toggle = on_toggle
        self.on_add = on_add
        self.summaries = []
        self.tiles = []
        self.slots = []
        self.drag = None

    def show(self, effects: list[Effect], selected: int | None, source: str) -> None:
        for child in self.winfo_children():
            child.destroy()
        self.summaries = []
        self.tiles = []
        self.slots = []
        self.drag = None
        self._terminal(f"▶  Wejście  ·  {source}")
        for i, effect in enumerate(effects):
            self.slots.append(self._connector())
            self._tile(i, effect, i == selected, len(effects))
        self.slots.append(self._connector())
        self._add_button()
        self._connector()
        self._terminal("◼  Wyjście")
        self.marker = ctk.CTkFrame(self, height=MARKER_HEIGHT, corner_radius=1, fg_color=theme.ACCENT)
        self.marker.place(x=0, y=HIDDEN, relwidth=1)

    def update_summaries(self) -> None:
        for effect, label in self.summaries:
            label.configure(text=summary(effect))

    def _terminal(self, text: str) -> None:
        ctk.CTkLabel(self, text=f"  {text}  ", height=26, corner_radius=13, fg_color=PILL, text_color=theme.MUTED,
                     font=ctk.CTkFont(size=12)).pack(anchor="center")

    def _connector(self) -> ctk.CTkFrame:
        holder = ctk.CTkFrame(self, fg_color="transparent", height=CONNECTOR_HEIGHT)
        holder.pack(fill="x")
        ctk.CTkFrame(holder, width=2, height=CONNECTOR_HEIGHT, corner_radius=0, fg_color=LINE).place(
            relx=0.5, rely=0, anchor="n"
        )
        return holder

    def _add_button(self) -> None:
        button = ctk.CTkButton(self, text="+  Dodaj efekt", height=36, corner_radius=10, fg_color="transparent",
                               border_width=1, border_color=LINE, text_color=theme.MUTED, hover_color=theme.CARD)
        button.configure(command=lambda: self._open_menu(button))
        button.pack(fill="x")

    def _open_menu(self, button: ctk.CTkButton) -> None:
        menu = tk.Menu(self, tearoff=0)
        for index, (title, _, names) in enumerate(CATEGORIES):
            if index:
                menu.add_separator()
            menu.add_command(label=title, state="disabled")
            for name in names:
                cls = self.effect_classes[name]
                menu.add_command(label=f"    {cls.name}", command=lambda cls=cls: self.on_add(cls))
        menu.tk_popup(button.winfo_rootx(), button.winfo_rooty() + button.winfo_height())

    def _press(self, i: int, event) -> None:
        self.drag = {"source": i, "start": event.y_root, "moving": False, "slot": i}

    def _drag(self, event) -> None:
        drag = self.drag
        if drag is None or (not drag["moving"] and abs(event.y_root - drag["start"]) < DRAG_THRESHOLD):
            return
        tile = self.tiles[drag["source"]]
        if not drag["moving"]:
            drag["moving"] = True
            drag["border"] = tile.cget("border_color")
            tile.configure(fg_color=theme.SELECTED, border_color=theme.ACCENT)
        self._autoscroll(event.y_root)
        drag["slot"] = sum(t.winfo_rooty() + t.winfo_height() / 2 < event.y_root for t in self.tiles)
        unchanged = drag["slot"] in (drag["source"], drag["source"] + 1)
        slot = self.slots[drag["slot"]]
        y = HIDDEN if unchanged else slot.winfo_y() + (slot.winfo_height() - MARKER_HEIGHT) // 2
        self.marker.place_configure(y=y)
        self.marker.lift()

    def _release(self, _event) -> None:
        drag, self.drag = self.drag, None
        if drag is None:
            return
        source = drag["source"]
        if not drag["moving"]:
            self.on_select(source)
            return
        target = drag["slot"] - 1 if drag["slot"] > source else drag["slot"]
        if target != source:
            self.on_move(source, target - source)
            return
        self.tiles[source].configure(fg_color=theme.CARD, border_color=drag["border"])
        self.marker.place_configure(y=HIDDEN)

    def _autoscroll(self, y_root: int) -> None:
        canvas = getattr(self.master, "_parent_canvas", None)
        if canvas is None:
            return
        top = canvas.winfo_rooty()
        if y_root < top + SCROLL_EDGE:
            canvas.yview_scroll(-1, "units")
        elif y_root > top + canvas.winfo_height() - SCROLL_EDGE:
            canvas.yview_scroll(1, "units")

    def _tile(self, i: int, effect: Effect, active: bool, count: int) -> None:
        tile = ctk.CTkFrame(self, fg_color=theme.CARD, corner_radius=10, border_width=2,
                            border_color=theme.ACCENT if active else theme.CARD)
        tile.pack(fill="x")
        tile.grid_columnconfigure(1, weight=1)
        color = CATEGORY_COLOR.get(type(effect).__name__, theme.ACCENT) if effect.enabled else BYPASSED_BADGE
        badge = ctk.CTkLabel(tile, text=str(i + 1), width=28, height=28, corner_radius=14, fg_color=color,
                             text_color="white", font=ctk.CTkFont(size=13, weight="bold"))
        badge.grid(row=0, column=0, rowspan=2, padx=(10, 10), pady=10)
        name = ctk.CTkLabel(tile, text=effect.name, anchor="w", height=18,
                            text_color=None if effect.enabled else BYPASSED_TEXT,
                            font=ctk.CTkFont(size=13, weight="bold"))
        name.grid(row=0, column=1, sticky="sew", pady=(9, 0))
        details = ctk.CTkLabel(tile, text=summary(effect), anchor="w", height=16, text_color=theme.MUTED,
                               font=ctk.CTkFont(size=11))
        details.grid(row=1, column=1, sticky="new", pady=(0, 9))
        self.summaries.append((effect, details))
        self.tiles.append(tile)
        for widget in (tile, badge, name, details):
            widget.bind("<ButtonPress-1>", lambda event, i=i: self._press(i, event))
            widget.bind("<B1-Motion>", self._drag)
            widget.bind("<ButtonRelease-1>", self._release)

        switch = ctk.CTkSwitch(tile, text="", width=30, switch_width=26, switch_height=14,
                               progress_color=theme.GREEN, command=lambda: self.on_toggle(i))
        if effect.enabled:
            switch.select()
        switch.grid(row=0, column=2, rowspan=2, padx=(4, 0))
        small = {"width": 22, "height": 18, "fg_color": "transparent", "hover_color": theme.NEUTRAL,
                 "text_color": ("gray25", "gray75"), "text_color_disabled": ("gray75", "gray32"),
                 "font": ctk.CTkFont(size=10)}
        ctk.CTkButton(tile, text="▲", state="normal" if i > 0 else "disabled",
                      command=lambda: self.on_move(i, -1), **small).grid(row=0, column=3, sticky="s", pady=(8, 0))
        ctk.CTkButton(tile, text="▼", state="normal" if i < count - 1 else "disabled",
                      command=lambda: self.on_move(i, 1), **small).grid(row=1, column=3, sticky="n", pady=(0, 8))
        ctk.CTkButton(tile, text="✕", width=26, height=26, fg_color="transparent", hover_color=theme.RED_HOVER,
                      text_color=("gray25", "gray75"), command=lambda: self.on_remove(i)).grid(
            row=0, column=4, rowspan=2, padx=(2, 8)
        )
