import copy
import os
import sys
import threading
import time
from concurrent.futures import Future
from tkinter import filedialog, messagebox

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from audiofx.audio import device
from audiofx.audio.files import load_wav, save_wav
from audiofx.chain import EffectChain
from audiofx.effects import ALL_EFFECTS
from audiofx.gui import theme
from audiofx.gui.chain_list import ChainList
from audiofx.gui.effect_panel import EffectPanel
from audiofx.gui.plots import BACKGROUND, COLOR_PLAYHEAD, plot_comparison, plot_empty, plot_recording
from audiofx.gui.record_panel import RecordPanel
from audiofx.presets import PRESETS, build_chain

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SIDEBAR_WIDTH = 340
WINDOW_SIZE = (1440, 900)
MIN_SIZE = (1140, 680)
SCREEN_MARGIN = (60, 110)
POLL_MS = 100
PLAYHEAD_MS = 30
MAX_NAME_LENGTH = 30
NO_PRESET = "— własny łańcuch —"
ORIGINAL = "oryginał"
RESULT = "wynik"
MODIFIER = "Command" if sys.platform == "darwin" else "Control"
MOD_SYMBOL = "⌘" if sys.platform == "darwin" else "Ctrl+"


def _shorten(text: str) -> str:
    return text if len(text) <= MAX_NAME_LENGTH else text[: MAX_NAME_LENGTH - 1] + "…"


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Efekty dźwiękowe")
        self._fit_to_screen()
        self.signal = None
        self.result = None
        self.sample_rate = 44100
        self.source_info = "Wczytaj plik WAV lub nagraj dźwięk"
        self.chain = EffectChain()
        self.selected = None
        self.effect_classes = {cls.name: cls for cls in ALL_EFFECTS}
        self.axes = {"before": (), "after": ()}
        self.playheads = []
        self.play_token = 0
        self.background = None
        self._build()
        self._refresh_chain()
        self._draw()
        self._bind_shortcuts()
        self.protocol("WM_DELETE_WINDOW", self._close)

    def _fit_to_screen(self) -> None:
        screen_w, screen_h = self.winfo_screenwidth(), self.winfo_screenheight()
        width = min(WINDOW_SIZE[0], screen_w - SCREEN_MARGIN[0])
        height = min(WINDOW_SIZE[1], screen_h - SCREEN_MARGIN[1])
        self.geometry(f"{width}x{height}+{(screen_w - width) // 2}+{max(0, (screen_h - height) // 3)}")
        self.minsize(min(MIN_SIZE[0], width), min(MIN_SIZE[1], height))

    def _section(self, master, text: str, row: int) -> None:
        theme.section_label(master, text).grid(row=row, column=0, padx=12, pady=(16, 6), sticky="w")

    def _build(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build_sidebar()
        self._build_main()
        self._build_status()

    def _build_sidebar(self) -> None:
        sidebar = ctk.CTkFrame(self, width=SIDEBAR_WIDTH, corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        sidebar.grid_columnconfigure(0, weight=1)
        sidebar.grid_rowconfigure(1, weight=1)

        title = ctk.CTkFrame(sidebar, fg_color="transparent")
        title.grid(row=0, column=0, padx=20, pady=(16, 0), sticky="w")
        ctk.CTkLabel(title, text="Efekty dźwiękowe", font=ctk.CTkFont(size=20, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(title, text=f"{len(ALL_EFFECTS)} efektów  ·  łańcuch  ·  presety", font=ctk.CTkFont(size=12),
                     text_color=theme.MUTED).pack(anchor="w")
        controls = ctk.CTkScrollableFrame(sidebar, fg_color="transparent", scrollbar_button_color=("gray78", "gray22"),
                                          scrollbar_button_hover_color=("gray60", "gray35"))
        controls.grid(row=1, column=0, padx=(8, 0), pady=(0, 8), sticky="nsew")
        controls.grid_columnconfigure(0, weight=1)

        self._section(controls, "ŹRÓDŁO", 0)
        source = ctk.CTkFrame(controls, fg_color=theme.CARD, corner_radius=8)
        source.grid(row=1, column=0, padx=12, sticky="ew")
        source.grid_columnconfigure(0, weight=1)
        self.source_name = ctk.CTkLabel(source, text="Brak nagrania", anchor="w",
                                        font=ctk.CTkFont(size=14, weight="bold"))
        self.source_name.grid(row=0, column=0, padx=12, pady=(10, 0), sticky="ew")
        self.source_details = ctk.CTkLabel(source, text="Wczytaj plik lub nagraj dźwięk z mikrofonu", anchor="w",
                                           font=ctk.CTkFont(size=12), text_color=theme.MUTED)
        self.source_details.grid(row=1, column=0, padx=12, pady=(0, 10), sticky="ew")
        self.load_button = ctk.CTkButton(controls, text=f"Wczytaj plik WAV…   {MOD_SYMBOL}O", height=32,
                                         fg_color=theme.NEUTRAL, hover_color=theme.NEUTRAL_HOVER, command=self._load)
        self.load_button.grid(row=2, column=0, padx=12, pady=(10, 0), sticky="ew")
        theme.section_label(controls, "LUB NAGRAJ Z MIKROFONU").grid(row=3, column=0, padx=12, pady=(12, 4),
                                                                   sticky="w")
        self.record_panel = RecordPanel(controls, self._recording_started, self._recording_progress, self._recorded,
                                        self._recording_failed)
        self.record_panel.grid(row=4, column=0, padx=12, sticky="ew")

        self._section(controls, "PRESET", 5)
        self.preset_menu = ctk.CTkOptionMenu(controls, values=[NO_PRESET, *PRESETS], command=self._load_preset,
                                             height=32, **theme.MENU_COLORS)
        self.preset_menu.grid(row=6, column=0, padx=12, sticky="ew")

        self._section(controls, "ŁAŃCUCH EFEKTÓW", 7)
        adding = ctk.CTkFrame(controls, fg_color="transparent")
        adding.grid(row=8, column=0, padx=12, sticky="ew")
        adding.grid_columnconfigure(0, weight=1)
        self.effect_menu = ctk.CTkOptionMenu(adding, values=list(self.effect_classes), width=0, height=32,
                                             **theme.MENU_COLORS)
        self.effect_menu.grid(row=0, column=0, sticky="ew")
        ctk.CTkButton(adding, text="+ Dodaj", width=80, height=32, fg_color=theme.ACCENT,
                      hover_color=theme.ACCENT_HOVER, command=self._add_effect).grid(row=0, column=1, padx=(8, 0))
        self.chain_list = ChainList(controls, self._select, self._move, self._remove)
        self.chain_list.grid(row=9, column=0, padx=12, pady=(8, 0), sticky="ew")

        self._section(controls, "PARAMETRY", 10)
        self.params_header = ctk.CTkFrame(controls, fg_color="transparent")
        self.params_header.grid(row=11, column=0, padx=12, sticky="ew")
        self.params_header.grid_columnconfigure(0, weight=1)
        self.params_name = ctk.CTkLabel(self.params_header, text="", anchor="w",
                                        font=ctk.CTkFont(size=15, weight="bold"))
        self.params_name.grid(row=0, column=0, sticky="ew")
        ctk.CTkButton(self.params_header, text="Domyślne", width=80, height=24, fg_color="transparent",
                      border_width=1, border_color=theme.NEUTRAL, text_color=("gray20", "gray80"),
                      hover_color=theme.NEUTRAL, command=self._reset_params).grid(row=0, column=1)
        self.panel = EffectPanel(controls, self._mark_stale)
        self.panel.grid(row=12, column=0, padx=12, pady=(0, 16), sticky="ew")

    def _build_main(self) -> None:
        main = ctk.CTkFrame(self, fg_color=BACKGROUND, corner_radius=0)
        main.grid(row=0, column=1, sticky="nsew")
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(1, weight=1)

        toolbar = ctk.CTkFrame(main, fg_color="transparent")
        toolbar.grid(row=0, column=0, padx=16, pady=(14, 4), sticky="ew")
        toolbar.grid_columnconfigure(2, weight=1)
        self.process_button = ctk.CTkButton(
            toolbar, text=f"Przetwórz   {MOD_SYMBOL}↵", width=160, height=38,
            font=ctk.CTkFont(size=14, weight="bold"), fg_color=theme.GREEN, hover_color=theme.GREEN_HOVER,
            command=self._process,
        )
        self.process_button.grid(row=0, column=0)
        self.stale_badge = ctk.CTkLabel(toolbar, text="● wynik nieaktualny", text_color=theme.ORANGE,
                                        font=ctk.CTkFont(size=12))
        self.stale_badge.grid(row=0, column=1, padx=(12, 0))
        self.stale_badge.grid_remove()

        playback = ctk.CTkFrame(toolbar, fg_color=theme.CARD, corner_radius=8)
        playback.grid(row=0, column=3, padx=(0, 12))
        theme.section_label(playback, "ODSŁUCH").grid(row=0, column=0, padx=(12, 8))
        self.play_buttons = {}
        buttons = [
            (ORIGINAL, "▶ Oryginał", lambda: self._play(ORIGINAL)),
            (RESULT, "▶ Wynik", lambda: self._play(RESULT)),
            (None, "■ Stop", self._stop_playback),
        ]
        for column, (key, text, command) in enumerate(buttons, start=1):
            button = ctk.CTkButton(playback, text=text, width=88, height=30, fg_color=theme.NEUTRAL,
                                   hover_color=theme.NEUTRAL_HOVER, command=command)
            button.grid(row=0, column=column, padx=(0, 4 if column < 3 else 6), pady=5)
            if key is not None:
                self.play_buttons[key] = button
        ctk.CTkButton(toolbar, text=f"Zapisz…   {MOD_SYMBOL}S", width=120, height=38, fg_color="transparent",
                      border_width=1, border_color=theme.NEUTRAL, hover_color=theme.NEUTRAL,
                      command=self._save).grid(row=0, column=4, sticky="e")

        self.figure = Figure(figsize=(9, 6), layout="constrained", facecolor=BACKGROUND)
        self.canvas = FigureCanvasTkAgg(self.figure, master=main)
        self.canvas.get_tk_widget().configure(background=BACKGROUND, highlightthickness=0)
        self.canvas.get_tk_widget().grid(row=1, column=0, padx=8, pady=(0, 8), sticky="nsew")
        self.canvas.mpl_connect("draw_event", self._on_canvas_draw)

    def _build_status(self) -> None:
        bar = ctk.CTkFrame(self, height=28, corner_radius=0, fg_color=("gray85", "gray12"))
        bar.grid(row=1, column=0, columnspan=2, sticky="ew")
        bar.grid_columnconfigure(0, weight=1)
        self.status = ctk.CTkLabel(bar, text=self.source_info, anchor="w", height=28, text_color="gray65")
        self.status.grid(row=0, column=0, padx=12, sticky="ew")
        self.busy_bar = ctk.CTkProgressBar(bar, width=160, height=6, mode="indeterminate",
                                           progress_color=theme.ACCENT)
        self.busy_widgets = [self.load_button, self.process_button, self.preset_menu]

    def _bind_shortcuts(self) -> None:
        self.bind_all(f"<{MODIFIER}-o>", lambda _: self._load())
        self.bind_all(f"<{MODIFIER}-s>", lambda _: self._save())
        self.bind_all(f"<{MODIFIER}-Return>", lambda _: self._process())
        self.bind_all("<Escape>", lambda _: self._stop_playback())

    def _set_busy(self, busy: bool, status: str | None = None, progress: bool = False) -> None:
        state = "disabled" if busy else "normal"
        for widget in self.busy_widgets:
            widget.configure(state=state)
        self.record_panel.set_enabled(not busy)
        self.status.configure(text=status or self.source_info)
        if busy and progress:
            self.busy_bar.grid(row=0, column=1, padx=12)
            self.busy_bar.start()
        else:
            self.busy_bar.stop()
            self.busy_bar.grid_remove()

    def _busy(self) -> bool:
        return self.process_button.cget("state") == "disabled"

    def _mark_stale(self) -> None:
        if self.result is not None:
            self.stale_badge.grid()

    def _refresh_chain(self, select: int | None = None) -> None:
        if select is not None and self.chain.effects:
            self.selected = min(select, len(self.chain.effects) - 1)
        else:
            self.selected = None
        self.chain_list.show(self.chain.effects, self.selected)
        effect = None if self.selected is None else self.chain.effects[self.selected]
        if effect is None:
            self.params_header.grid_remove()
        else:
            self.params_name.configure(text=effect.name)
            self.params_header.grid()
        self.panel.show(effect)

    def _select(self, i: int) -> None:
        if i != self.selected:
            self._refresh_chain(i)

    def _chain_changed(self, select: int | None) -> None:
        self.preset_menu.set(NO_PRESET)
        self._refresh_chain(select)
        self._mark_stale()

    def _add_effect(self) -> None:
        self.chain.add(self.effect_classes[self.effect_menu.get()](self.sample_rate))
        self._chain_changed(len(self.chain.effects) - 1)

    def _remove(self, i: int) -> None:
        self.chain.remove(i)
        self._chain_changed(i if i < len(self.chain.effects) else i - 1)

    def _move(self, i: int, offset: int) -> None:
        j = i + offset
        if not 0 <= j < len(self.chain.effects):
            return
        self.chain.move(i, j)
        self._chain_changed(j)

    def _reset_params(self) -> None:
        if self.selected is None:
            return
        effect = self.chain.effects[self.selected]
        for p in effect.params:
            effect.set_param(p.name, p.default)
        self.panel.show(effect)
        self._mark_stale()

    def _load_preset(self, name: str) -> None:
        if name == NO_PRESET:
            return
        self.chain = build_chain(name, self.sample_rate)
        self._refresh_chain(0)
        self._mark_stale()

    def _set_signal(self, signal, sample_rate: int, name: str) -> None:
        self.signal = signal
        self.sample_rate = sample_rate
        self.result = None
        self.stale_badge.grid_remove()
        channels = "mono" if signal.ndim == 1 else "stereo" if signal.shape[1] == 2 else f"{signal.shape[1]} kanały"
        seconds = len(signal) / sample_rate
        details = f"{sample_rate} Hz   ·   {channels}   ·   {seconds:.2f} s"
        self.source_name.configure(text=_shorten(name))
        self.source_details.configure(text=details)
        self.source_info = f"{name}   ·   {details}"
        self.status.configure(text=self.source_info)
        self._draw()

    def _load(self) -> None:
        if self._busy():
            return
        path = filedialog.askopenfilename(
            initialdir=os.path.join(PROJECT_DIR, "samples"),
            filetypes=[("Pliki WAV", "*.wav"), ("Wszystkie pliki", "*")],
        )
        if not path:
            return
        try:
            signal, sample_rate = load_wav(path)
        except Exception as error:
            messagebox.showerror("Błąd wczytywania", str(error))
            return
        if len(signal) == 0:
            messagebox.showerror("Błąd wczytywania", f"Plik „{os.path.basename(path)}” jest pusty.")
            return
        self._stop_playback()
        self._set_signal(signal, sample_rate, os.path.basename(path))

    def _recording_started(self) -> None:
        self._stop_playback()
        self._set_busy(True, "Nagrywanie… mów do mikrofonu")

    def _recording_progress(self, signal, total_s: float, sample_rate: int) -> None:
        self.figure.clear()
        plot_recording(self.figure, signal, total_s, sample_rate)
        self.canvas.draw_idle()

    def _recorded(self, signal, sample_rate: int) -> None:
        self._set_busy(False)
        if len(signal) == 0:
            self._draw()
            messagebox.showwarning("Puste nagranie", "Nagranie zostało zatrzymane przed zapisaniem dźwięku.")
            return
        self._set_signal(signal, sample_rate, "Nagranie z mikrofonu")

    def _recording_failed(self, error: Exception) -> None:
        messagebox.showerror(
            "Błąd nagrywania",
            "Nie udało się rozpocząć nagrywania. Sprawdź, czy mikrofon jest podłączony i czy aplikacja "
            f"ma do niego dostęp (Ustawienia systemowe → Prywatność → Mikrofon).\n\n{error}",
        )

    def _process(self) -> None:
        if self._busy():
            return
        if self.signal is None:
            messagebox.showwarning("Brak nagrania", "Najpierw wczytaj plik WAV lub nagraj dźwięk.")
            return
        if not self.chain.effects:
            messagebox.showwarning("Pusty łańcuch", "Dodaj co najmniej jeden efekt albo wybierz preset.")
            return
        for effect in self.chain.effects:
            effect.sample_rate = self.sample_rate
        chain = copy.deepcopy(self.chain)
        signal = self.signal

        def task():
            start = time.perf_counter()
            return chain.process(signal), time.perf_counter() - start

        future = Future()

        def work():
            try:
                future.set_result(task())
            except Exception as error:
                future.set_exception(error)

        names = " → ".join(effect.name for effect in chain.effects)
        self._set_busy(True, f"Przetwarzanie: {names}…", progress=True)
        threading.Thread(target=work, daemon=True).start()
        self._wait(future)

    def _wait(self, future: Future) -> None:
        if not future.done():
            self.after(POLL_MS, self._wait, future)
            return
        self._set_busy(False)
        try:
            result, seconds = future.result()
        except Exception as error:
            messagebox.showerror("Błąd przetwarzania", f"Nie udało się przetworzyć nagrania.\n\n{error}")
            return
        self._stop_playback()
        self.result = result
        self.stale_badge.grid_remove()
        self.status.configure(text=f"{self.source_info}   ·   przetworzono w {seconds:.2f} s")
        self._draw()

    def _draw(self) -> None:
        self._stop_playhead()
        self.figure.clear()
        if self.signal is None:
            plot_empty(self.figure)
            self.axes = {"before": (), "after": ()}
        else:
            self.axes = plot_comparison(self.figure, self.signal, self.result, self.sample_rate)
        self.canvas.draw_idle()

    def _play(self, which: str) -> None:
        if self.record_panel.recorder is not None:
            return
        signal = self.signal if which == ORIGINAL else self.result
        if signal is None:
            messagebox.showwarning("Brak nagrania", "Nie ma czego odtworzyć.")
            return
        self._stop_playhead()
        try:
            device.play(signal, self.sample_rate)
        except Exception as error:
            messagebox.showerror("Błąd odtwarzania", f"Nie udało się odtworzyć dźwięku.\n\n{error}")
            return
        for key, button in self.play_buttons.items():
            button.configure(fg_color=theme.ACCENT if key == which else theme.NEUTRAL)
        self.status.configure(text=f"Odtwarzanie: {which}   ·   {self.source_info}")
        group = "before" if which == ORIGINAL else "after"
        self.playheads = [ax.axvline(0, color=COLOR_PLAYHEAD, linewidth=1.2, animated=True)
                          for ax in self.axes[group]]
        self.play_token += 1
        self.canvas.draw()
        self._tick_playhead(self.play_token, time.perf_counter(), len(signal) / self.sample_rate)

    def _tick_playhead(self, token: int, start: float, length_s: float) -> None:
        if token != self.play_token or not self.playheads:
            return
        elapsed = time.perf_counter() - start
        if elapsed > length_s:
            self._stop_playback()
            return
        for line in self.playheads:
            line.set_xdata([elapsed, elapsed])
        self._blit_playheads()
        self.after(PLAYHEAD_MS, self._tick_playhead, token, start, length_s)

    def _on_canvas_draw(self, _event) -> None:
        self.background = self.canvas.copy_from_bbox(self.figure.bbox)
        self._blit_playheads()

    def _blit_playheads(self) -> None:
        if not self.playheads or self.background is None:
            return
        self.canvas.restore_region(self.background)
        for line in self.playheads:
            line.axes.draw_artist(line)
        self.canvas.blit(self.figure.bbox)

    def _stop_playhead(self) -> None:
        self.play_token += 1
        for button in self.play_buttons.values():
            button.configure(fg_color=theme.NEUTRAL)
        if not self.playheads:
            return
        for line in self.playheads:
            line.remove()
        self.playheads = []
        self.canvas.draw_idle()

    def _stop_playback(self) -> None:
        device.stop()
        self._stop_playhead()
        if not self._busy():
            self.status.configure(text=self.source_info)

    def _save(self) -> None:
        if self.result is None:
            messagebox.showwarning("Brak wyniku", "Najpierw przetwórz nagranie.")
            return
        path = filedialog.asksaveasfilename(
            initialdir=os.path.join(PROJECT_DIR, "output"),
            defaultextension=".wav",
            filetypes=[("Pliki WAV", "*.wav")],
        )
        if not path:
            return
        try:
            save_wav(path, self.result, self.sample_rate)
        except Exception as error:
            messagebox.showerror("Błąd zapisu", f"Nie udało się zapisać pliku.\n\n{error}")
            return
        self.status.configure(text=f"Zapisano: {path}")

    def _close(self) -> None:
        self.record_panel.cancel()
        device.stop()
        self.destroy()


def run() -> None:
    ctk.set_appearance_mode("dark")
    App().mainloop()
