import os
from tkinter import filedialog, messagebox

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from audiofx.audio import device
from audiofx.audio.files import load_wav, save_wav
from audiofx.chain import EffectChain
from audiofx.effects import ALL_EFFECTS
from audiofx.gui.effect_panel import EffectPanel
from audiofx.gui.plots import BACKGROUND, plot_comparison

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SIDEBAR_WIDTH = 300


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Efekty dźwiękowe")
        self.geometry("1360x820")
        self.minsize(1000, 640)
        self.signal = None
        self.result = None
        self.sample_rate = 44100
        self.effect_classes = {cls.name: cls for cls in ALL_EFFECTS}
        self._build()
        self._select_effect(ALL_EFFECTS[0].name)

    def _build(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        sidebar = ctk.CTkFrame(self, width=SIDEBAR_WIDTH, corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        sidebar.grid_columnconfigure(0, weight=1)
        sidebar.grid_rowconfigure(5, weight=1)

        ctk.CTkLabel(sidebar, text="Efekty dźwiękowe", font=ctk.CTkFont(size=20, weight="bold")).grid(
            row=0, column=0, padx=20, pady=(20, 16), sticky="w"
        )
        ctk.CTkButton(sidebar, text="Wczytaj WAV", height=34, command=self._load).grid(
            row=1, column=0, padx=20, sticky="ew"
        )

        ctk.CTkLabel(sidebar, text="EFEKT", font=ctk.CTkFont(size=11, weight="bold"), text_color="gray60").grid(
            row=2, column=0, padx=20, pady=(20, 4), sticky="w"
        )
        ctk.CTkOptionMenu(sidebar, values=list(self.effect_classes), command=self._select_effect, height=32).grid(
            row=3, column=0, padx=20, sticky="ew"
        )
        self.panel = EffectPanel(sidebar)
        self.panel.grid(row=4, column=0, padx=20, pady=(4, 16), sticky="ew")

        actions = ctk.CTkFrame(sidebar, fg_color="transparent")
        actions.grid(row=6, column=0, padx=20, pady=(0, 20), sticky="ew")
        actions.grid_columnconfigure((0, 1, 2), weight=1)
        ctk.CTkButton(
            actions, text="Przetwórz", height=40, font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#2f9e6e", hover_color="#268259", command=self._process,
        ).grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 12))
        ctk.CTkLabel(actions, text="ODSŁUCH", font=ctk.CTkFont(size=11, weight="bold"), text_color="gray60").grid(
            row=1, column=0, columnspan=3, sticky="w", pady=(0, 4)
        )
        playback = [
            ("▶ Oryginał", lambda: self._play(self.signal)),
            ("▶ Wynik", lambda: self._play(self.result)),
            ("■ Stop", device.stop),
        ]
        for column, (text, command) in enumerate(playback):
            ctk.CTkButton(actions, text=text, width=0, height=32, fg_color="gray30", hover_color="gray25",
                          command=command).grid(row=2, column=column, sticky="ew", padx=(0 if column == 0 else 4, 0))
        ctk.CTkButton(actions, text="Zapisz wynik", height=32, fg_color="transparent", border_width=1,
                      command=self._save).grid(row=3, column=0, columnspan=3, sticky="ew", pady=(12, 0))

        self.figure = Figure(figsize=(9, 6), layout="constrained", facecolor=BACKGROUND)
        self.canvas = FigureCanvasTkAgg(self.figure, master=self)
        self.canvas.get_tk_widget().configure(background=BACKGROUND, highlightthickness=0)
        self.canvas.get_tk_widget().grid(row=0, column=1, sticky="nsew")

        self.status = ctk.CTkLabel(self, text="Wczytaj plik WAV", anchor="w", height=26,
                                   fg_color=("gray85", "gray12"), text_color="gray65", padx=12)
        self.status.grid(row=1, column=0, columnspan=2, sticky="ew")

    def _select_effect(self, name: str) -> None:
        self.effect = self.effect_classes[name](self.sample_rate)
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
        self.status.configure(
            text=f"{os.path.basename(path)}   ·   {self.sample_rate} Hz   ·   kanały: {channels}   ·   {seconds:.2f} s"
        )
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
            self.status.configure(text=f"Zapisano: {path}")


def run() -> None:
    ctk.set_appearance_mode("dark")
    App().mainloop()
