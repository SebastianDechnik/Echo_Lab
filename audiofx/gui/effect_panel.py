import customtkinter as ctk

from audiofx.effects.base import Effect, Param


def _format(p: Param, value: float) -> str:
    if isinstance(p.step, int):
        return str(int(value))
    decimals = len(f"{p.step:g}".split(".")[1]) if "." in f"{p.step:g}" else 0
    return f"{value:.{decimals}f}"


class EffectPanel(ctk.CTkFrame):
    def __init__(self, master, on_change):
        super().__init__(master, fg_color="transparent")
        self.on_change = on_change

    def show(self, effect: Effect | None) -> None:
        for child in self.winfo_children():
            child.destroy()
        if effect is None:
            ctk.CTkLabel(self, text="Zaznacz efekt w łańcuchu, aby zmienić jego parametry.", anchor="w",
                         justify="left", wraplength=260, text_color=("gray40", "gray55")).pack(fill="x", pady=(2, 0))
            return
        for p in effect.params:
            self._add_slider(effect, p)

    def _add_slider(self, effect: Effect, p: Param) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(10, 0))
        ctk.CTkLabel(header, text=p.label, anchor="w").pack(side="left")
        value_label = ctk.CTkLabel(header, text=_format(p, getattr(effect, p.name)), anchor="e",
                                   font=ctk.CTkFont(family="Menlo", size=12), text_color=("gray30", "gray70"))
        value_label.pack(side="right")

        def changed(value: float) -> None:
            effect.set_param(p.name, value)
            value_label.configure(text=_format(p, getattr(effect, p.name)))
            self.on_change()

        slider = ctk.CTkSlider(
            self,
            from_=p.min,
            to=p.max,
            number_of_steps=round((p.max - p.min) / p.step),
            command=changed,
        )
        slider.set(getattr(effect, p.name))
        slider.pack(fill="x", pady=(2, 0))
