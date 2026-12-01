import customtkinter as ctk

from audiofx.effects.base import Effect, Param
from audiofx.gui import theme

DESCRIPTIONS = {
    "Delay": "Pojedyncza, opóźniona kopia dźwięku dodana do oryginału.",
    "Echo": "Powtórzenia dźwięku, które cichną z każdym odbiciem dzięki sprzężeniu zwrotnemu.",
    "Reverb": "Pogłos pomieszczenia z gęstych odbić filtrów grzebieniowych i wszechprzepustowych.",
    "Flanger": "Bardzo krótkie, zmienne opóźnienie (1–10 ms) daje przesuwające się wycięcia w widmie.",
    "Phaser": "Kaskada filtrów wszechprzepustowych sterowanych LFO tworzy wędrujące wycięcia.",
    "Tremolo": "Okresowe zmiany głośności sterowane wolnym oscylatorem (LFO).",
    "Distortion": "Miękkie obcinanie funkcją tanh. Im większy stopień, tym ostrzejsze brzmienie.",
    "Chorus": "Kopia opóźniona o 20–30 ms z lekko pływającą wysokością brzmi jak kilka głosów.",
    "Bitcrusher": "Mniej bitów i rzadsze próbkowanie dają szorstkie brzmienie starych konsol.",
}
WRAP = 240


def format_value(p: Param, value: float) -> str:
    if isinstance(p.step, int):
        return str(int(value))
    decimals = len(f"{p.step:g}".split(".")[1]) if "." in f"{p.step:g}" else 0
    return f"{value:.{decimals}f}"


class EffectPanel(ctk.CTkFrame):
    def __init__(self, master, on_change, on_toggle):
        super().__init__(master, fg_color="transparent")
        self.on_change = on_change
        self.on_toggle = on_toggle

    def show(self, effect: Effect | None) -> None:
        for child in self.winfo_children():
            child.destroy()
        if effect is None:
            ctk.CTkLabel(self, text="Kliknij efekt w łańcuchu,\naby zmienić jego parametry.", justify="center",
                         text_color=theme.MUTED).pack(fill="x", pady=(48, 0))
            return
        ctk.CTkLabel(self, text=effect.name, anchor="w", font=ctk.CTkFont(size=20, weight="bold")).pack(fill="x")
        ctk.CTkLabel(self, text=DESCRIPTIONS.get(type(effect).__name__, ""), anchor="w", justify="left",
                     wraplength=WRAP, font=ctk.CTkFont(size=12), text_color=theme.MUTED).pack(fill="x", pady=(2, 12))
        switch = ctk.CTkSwitch(self, text="Efekt włączony", progress_color=theme.GREEN,
                               command=lambda: self._toggle(effect))
        if effect.enabled:
            switch.select()
        switch.pack(anchor="w", pady=(0, 8))
        for p in effect.params:
            self._add_slider(effect, p)
        ctk.CTkButton(self, text="Przywróć domyślne", height=30, fg_color="transparent", border_width=1,
                      border_color=theme.NEUTRAL, text_color=("gray20", "gray80"), hover_color=theme.NEUTRAL,
                      command=lambda: self._reset(effect)).pack(fill="x", pady=(28, 0))

    def _toggle(self, effect: Effect) -> None:
        effect.enabled = not effect.enabled
        self.after_idle(self.on_toggle)

    def _reset(self, effect: Effect) -> None:
        for p in effect.params:
            effect.set_param(p.name, p.default)
        self.show(effect)
        self.on_change()

    def _add_slider(self, effect: Effect, p: Param) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(18, 0))
        ctk.CTkLabel(header, text=p.label, anchor="w", font=ctk.CTkFont(size=13)).pack(side="left")
        value_label = ctk.CTkLabel(header, text=format_value(p, getattr(effect, p.name)), anchor="e",
                                   font=ctk.CTkFont(family="Menlo", size=13, weight="bold"))
        value_label.pack(side="right")

        def changed(value: float) -> None:
            effect.set_param(p.name, value)
            value_label.configure(text=format_value(p, getattr(effect, p.name)))
            self.on_change()

        slider = ctk.CTkSlider(
            self,
            from_=p.min,
            to=p.max,
            number_of_steps=round((p.max - p.min) / p.step),
            command=changed,
        )
        slider.set(getattr(effect, p.name))
        slider.pack(fill="x", pady=(4, 0))
        limits = ctk.CTkFrame(self, fg_color="transparent")
        limits.pack(fill="x")
        for side, value in (("left", p.min), ("right", p.max)):
            ctk.CTkLabel(limits, text=format_value(p, value), height=14, font=ctk.CTkFont(size=10),
                         text_color=theme.MUTED).pack(side=side, padx=4)
