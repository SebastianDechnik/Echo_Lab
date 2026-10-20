import tkinter as tk
from tkinter import ttk

from audiofx.effects.base import Effect


class EffectPanel(ttk.Frame):
    def show(self, effect: Effect) -> None:
        for child in self.winfo_children():
            child.destroy()
        for p in effect.params:
            ttk.Label(self, text=p.label).pack(anchor=tk.W, pady=(6, 0))
            scale = tk.Scale(
                self,
                from_=p.min,
                to=p.max,
                resolution=p.step,
                orient=tk.HORIZONTAL,
                length=240,
                command=lambda value, name=p.name: effect.set_param(name, float(value)),
            )
            scale.set(getattr(effect, p.name))
            scale.pack(fill=tk.X)
