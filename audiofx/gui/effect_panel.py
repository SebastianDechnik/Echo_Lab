import customtkinter as ctk

from audiofx.effects.base import Effect, Param


def _format(p: Param, value: float) -> str:
    if isinstance(p.step, int):
        return str(int(value))
    decimals = len(f"{p.step:g}".split(".")[1]) if "." in f"{p.step:g}" else 0
    return f"{value:.{decimals}f}"


class EffectPanel(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")

    def show(self, effect: Effect) -> None:
        for child in self.winfo_children():
            child.destroy()
        for p in effect.params:
            self._add_slider(effect, p)

    def _add_slider(self, effect: Effect, p: Param) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(10, 0))
        ctk.CTkLabel(header, text=p.label, anchor="w").pack(side="left")
        value_label = ctk.CTkLabel(header, text="", anchor="e", text_color=("gray30", "gray70"))
        value_label.pack(side="right")

        def changed(value: float) -> None:
            effect.set_param(p.name, value)
            value_label.configure(text=_format(p, getattr(effect, p.name)))

        slider = ctk.CTkSlider(
            self,
            from_=p.min,
            to=p.max,
            number_of_steps=round((p.max - p.min) / p.step),
            command=changed,
        )
        slider.set(getattr(effect, p.name))
        slider.pack(fill="x")
        changed(getattr(effect, p.name))
