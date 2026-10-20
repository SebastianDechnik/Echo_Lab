import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from audiofx.audio import device
from audiofx.audio.files import load_wav, save_wav
from audiofx.chain import EffectChain
from audiofx.effects import ALL_EFFECTS
from audiofx.gui.effect_panel import EffectPanel
from audiofx.gui.plots import plot_comparison

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Efekty dźwiękowe")
        self.geometry("1280x800")
        self.signal = None
        self.result = None
        self.sample_rate = 44100
        self.effect_classes = {cls.name: cls for cls in ALL_EFFECTS}
        self._build()
        self._select_effect()

    def _build(self) -> None:
        self.status = tk.StringVar(value="Wczytaj plik WAV")
        ttk.Label(self, textvariable=self.status, relief=tk.SUNKEN, padding=4).pack(side=tk.BOTTOM, fill=tk.X)

        controls = ttk.Frame(self, padding=10)
        controls.pack(side=tk.LEFT, fill=tk.Y)
        ttk.Button(controls, text="Wczytaj WAV", command=self._load).pack(fill=tk.X)
        ttk.Label(controls, text="Efekt").pack(anchor=tk.W, pady=(12, 0))
        self.effect_name = tk.StringVar(value=ALL_EFFECTS[0].name)
        combo = ttk.Combobox(controls, textvariable=self.effect_name, values=list(self.effect_classes), state="readonly")
        combo.pack(fill=tk.X)
        combo.bind("<<ComboboxSelected>>", lambda _: self._select_effect())
        self.panel = EffectPanel(controls)
        self.panel.pack(fill=tk.X, pady=(0, 12))
        buttons = [
            ("Przetwórz", self._process),
            ("Odtwórz oryginał", lambda: self._play(self.signal)),
            ("Odtwórz wynik", lambda: self._play(self.result)),
            ("Stop", device.stop),
            ("Zapisz wynik", self._save),
        ]
        for text, command in buttons:
            ttk.Button(controls, text=text, command=command).pack(fill=tk.X, pady=2)

        self.figure = Figure(figsize=(9, 6), layout="constrained")
        self.canvas = FigureCanvasTkAgg(self.figure, master=self)
        self.canvas.get_tk_widget().pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

    def _select_effect(self) -> None:
        self.effect = self.effect_classes[self.effect_name.get()](self.sample_rate)
        self.panel.show(self.effect)

    def _load(self) -> None:
        path = filedialog.askopenfilename(
            initialdir=os.path.join(PROJECT_DIR, "samples"),
            filetypes=[("Pliki WAV", "*.wav"), ("Wszystkie pliki", "*")],
        )
        if not path:
            return
        try:
            self.signal, self.sample_rate = load_wav(path)
        except Exception as error:
            messagebox.showerror("Błąd wczytywania", str(error))
            return
        self.result = None
        channels = 1 if self.signal.ndim == 1 else self.signal.shape[1]
        seconds = len(self.signal) / self.sample_rate
        self.status.set(f"{os.path.basename(path)}  |  {self.sample_rate} Hz  |  kanały: {channels}  |  {seconds:.2f} s")
        self._draw()

    def _process(self) -> None:
        if self.signal is None:
            messagebox.showwarning("Brak nagrania", "Najpierw wczytaj plik WAV.")
            return
        self.effect.sample_rate = self.sample_rate
        try:
            self.result = EffectChain([self.effect]).process(self.signal)
        except NotImplementedError:
            messagebox.showinfo("Brak efektu", f"Efekt „{self.effect.name}” nie jest jeszcze zaimplementowany.")
            return
        self._draw()

    def _draw(self) -> None:
        self.figure.clear()
        plot_comparison(self.figure, self.signal, self.result, self.sample_rate)
        self.canvas.draw_idle()

    def _play(self, signal) -> None:
        if signal is None:
            messagebox.showwarning("Brak nagrania", "Nie ma czego odtworzyć.")
            return
        device.play(signal, self.sample_rate)

    def _save(self) -> None:
        if self.result is None:
            messagebox.showwarning("Brak wyniku", "Najpierw przetwórz nagranie.")
            return
        path = filedialog.asksaveasfilename(
            initialdir=os.path.join(PROJECT_DIR, "output"),
            defaultextension=".wav",
            filetypes=[("Pliki WAV", "*.wav")],
        )
        if path:
            save_wav(path, self.result, self.sample_rate)
            self.status.set(f"Zapisano: {path}")


def run() -> None:
    App().mainloop()
