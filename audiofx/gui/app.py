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

from audiofx.audio.device import Player
from audiofx.audio.files import SAVE_FORMATS, load_audio, save_audio
from audiofx.chain import EffectChain
from audiofx.effects import ALL_EFFECTS
from audiofx.gui import theme
from audiofx.gui.chain_list import ChainList
from audiofx.gui.effect_panel import EffectPanel
from audiofx.gui.plots import BACKGROUND, COLOR_PLAYHEAD, plot_comparison, plot_empty, plot_recording
from audiofx.gui.record_panel import RecordPanel
from audiofx.presets import PRESETS, build_chain, chain_to_entries, load_user_presets, save_user_presets

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
USER_PRESETS_PATH = os.path.join(PROJECT_DIR, "user_presets.json")
APP_NAME = "Echo Lab"
USER_MARK = "★ "
MAX_PRESET_NAME = 40
SIDEBAR_WIDTH = 310
WINDOW_SIZE = (1400, 900)
MIN_SIZE = (1100, 680)
DIVIDER = ("gray78", "gray26")
ICON_EMPTY = ("gray75", "gray28")
RECORDING_NAME = "Nagranie z mikrofonu"
SCREEN_MARGIN = (60, 110)
POLL_MS = 20
LIVE_DELAY_MS = 60
REDRAW_DELAY_MS = 450
PLAYHEAD_MS = 30
MAX_NAME_LENGTH = 30
MAX_SOURCE_LABEL = 20
STATUS_BAR = ("gray85", "gray12")
NO_PRESET = "— własny łańcuch —"
SAVE_TYPES = [("WAV (bez kompresji)", ".wav"), ("FLAC (bezstratny)", ".flac"), ("MP3 (mały plik)", ".mp3")]
ORIGINAL = "oryginał"
RESULT = "wynik"
MODIFIER = "Command" if sys.platform == "darwin" else "Control"
MOD_SYMBOL = "⌘" if sys.platform == "darwin" else "Ctrl+"


def _shorten(text: str, limit: int = MAX_NAME_LENGTH) -> str:
    return text if len(text) <= limit else text[: limit - 1] + "…"


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self._fit_to_screen()
        self.signal = None
        self.result = None
        self.sample_rate = 44100
        self.source_info = "Wczytaj plik dźwiękowy lub nagraj dźwięk"
        self.source_label = "brak nagrania"
        self.chain = EffectChain()
        self.selected = None
        try:
            self.user_presets = load_user_presets(USER_PRESETS_PATH)
        except ValueError as error:
            self.user_presets = {}
            self.after(200, messagebox.showwarning, "Własne presety", str(error))
        self.axes = {"before": (), "after": ()}
        self.drawn_result = None
        self.version = 0
        self.result_version = -1
        self.processing = False
        self.scheduled = None
        self.redraw_scheduled = None
        self.player = Player()
        self.playing = None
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

    def _section(self, master, text: str, row: int, first: bool = False) -> None:
        frame = ctk.CTkFrame(master, fg_color="transparent")
        frame.grid(row=row, column=0, padx=12, pady=(10 if first else 22, 10), sticky="ew")
        if not first:
            ctk.CTkFrame(frame, height=1, fg_color=DIVIDER).pack(fill="x", pady=(0, 16))
        theme.section_label(frame, text).pack(anchor="w")

    def _scrollable(self, master) -> ctk.CTkScrollableFrame:
        frame = ctk.CTkScrollableFrame(master, fg_color="transparent", scrollbar_button_color=("gray78", "gray22"),
                                       scrollbar_button_hover_color=("gray60", "gray35"))
        frame.grid_columnconfigure(0, weight=1)
        return frame

    def _build(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build_sidebar()
        self._build_main()
        self._build_status()
        self._live_toggled()

    def _build_sidebar(self) -> None:
        sidebar = ctk.CTkFrame(self, width=SIDEBAR_WIDTH, corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        sidebar.grid_columnconfigure(0, weight=1)
        sidebar.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(sidebar, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(1, weight=1)
        theme.logo(header).grid(row=0, column=0, rowspan=2, padx=(20, 12), pady=(18, 16))
        ctk.CTkLabel(header, text=APP_NAME, height=20, anchor="w",
                     font=ctk.CTkFont(size=16, weight="bold")).grid(row=0, column=1, pady=(18, 0), sticky="sew")
        ctk.CTkLabel(header, text="Studio efektów audio", height=16, anchor="w", font=ctk.CTkFont(size=12),
                     text_color=theme.MUTED).grid(row=1, column=1, pady=(0, 16), sticky="new")
        ctk.CTkFrame(header, height=1, corner_radius=0, fg_color=DIVIDER).grid(row=2, column=0, columnspan=2,
                                                                                sticky="ew")
        self.chain_page = self._page(sidebar)
        controls = self._scrollable(self.chain_page)
        controls.grid(row=0, column=0, sticky="nsew")

        self._section(controls, "ŹRÓDŁO", 0, first=True)
        source = ctk.CTkFrame(controls, fg_color=theme.CARD, corner_radius=12)
        source.grid(row=1, column=0, padx=12, sticky="ew")
        source.grid_columnconfigure(1, weight=1)
        self.source_icon = ctk.CTkLabel(source, text="—", width=40, height=40, corner_radius=8, fg_color=ICON_EMPTY,
                                        text_color=theme.MUTED, font=ctk.CTkFont(size=10, weight="bold"))
        self.source_icon.grid(row=0, column=0, rowspan=2, padx=(14, 12), pady=14)
        self.source_name = ctk.CTkLabel(source, text="Brak nagrania", height=18, anchor="w",
                                        font=ctk.CTkFont(size=13, weight="bold"))
        self.source_name.grid(row=0, column=1, padx=(0, 14), pady=(14, 0), sticky="sew")
        self.source_details = ctk.CTkLabel(source, text="Wczytaj plik lub nagraj", height=16, anchor="w",
                                           font=ctk.CTkFont(size=11), text_color=theme.MUTED)
        self.source_details.grid(row=1, column=1, padx=(0, 14), pady=(0, 14), sticky="new")
        ctk.CTkFrame(source, height=1, corner_radius=0, fg_color=DIVIDER).grid(row=2, column=0, columnspan=2,
                                                                                sticky="ew")
        self.record_panel = RecordPanel(source, self._load, self._recording_started, self._recording_progress,
                                        self._recorded, self._recording_failed)
        self.record_panel.grid(row=3, column=0, columnspan=2, padx=14, pady=14, sticky="ew")
        self.load_button = self.record_panel.open_button

        self._section(controls, "PRESET", 5)
        self.preset_menu = ctk.CTkOptionMenu(controls, values=self._preset_names(), command=self._load_preset,
                                             height=34, **theme.MENU_COLORS)
        self.preset_menu.grid(row=6, column=0, padx=12, sticky="ew")
        preset_actions = ctk.CTkFrame(controls, fg_color="transparent")
        preset_actions.grid(row=7, column=0, padx=12, pady=(8, 0), sticky="ew")
        preset_actions.grid_columnconfigure((0, 1), weight=1, uniform="preset")
        ctk.CTkButton(preset_actions, text="Zapisz jako…", width=0, height=30, fg_color="transparent",
                      border_width=1, border_color=theme.NEUTRAL, text_color=("gray20", "gray80"),
                      hover_color=theme.NEUTRAL, command=self._save_preset).grid(row=0, column=0, sticky="ew",
                                                                                padx=(0, 4))
        self.delete_preset_button = ctk.CTkButton(
            preset_actions, text="Usuń preset", width=0, height=30, fg_color="transparent", border_width=1,
            border_color=theme.NEUTRAL, text_color=("gray20", "gray80"), text_color_disabled=("gray60", "gray40"),
            hover_color=theme.RED_HOVER, state="disabled", command=self._delete_preset,
        )
        self.delete_preset_button.grid(row=0, column=1, sticky="ew", padx=(4, 0))

        self._section(controls, "ŁAŃCUCH EFEKTÓW", 8)
        self.chain_list = ChainList(controls, ALL_EFFECTS, self._select, self._move, self._remove,
                                    self._toggle_effect, self._add_effect)
        self.chain_list.grid(row=9, column=0, padx=12, pady=(4, 16), sticky="ew")

        self.effect_page = self._page(sidebar)
        self.effect_page.grid_rowconfigure(0, weight=0)
        self.effect_page.grid_rowconfigure(1, weight=1)
        header = ctk.CTkFrame(self.effect_page, fg_color="transparent")
        header.grid(row=0, column=0, padx=(12, 20), pady=(8, 0), sticky="ew")
        header.grid_columnconfigure(1, weight=1)
        ctk.CTkButton(header, text="‹  Łańcuch efektów", width=0, height=30, anchor="w", fg_color="transparent",
                      hover_color=theme.CARD, text_color=theme.MUTED, font=ctk.CTkFont(size=13),
                      command=self._show_chain).grid(row=0, column=0, sticky="w")
        self.effect_position = ctk.CTkLabel(header, text="", text_color=theme.MUTED, font=ctk.CTkFont(size=12))
        self.effect_position.grid(row=0, column=1, sticky="e")
        content = self._scrollable(self.effect_page)
        content.grid(row=1, column=0, sticky="nsew")
        self.panel = EffectPanel(content, self._changed, lambda: self._chain_changed(self.selected))
        self.panel.grid(row=0, column=0, padx=12, pady=(14, 16), sticky="ew")
        self.chain_page.lift()

    def _page(self, sidebar: ctk.CTkFrame) -> ctk.CTkFrame:
        page = ctk.CTkFrame(sidebar, corner_radius=0, fg_color=sidebar.cget("fg_color"))
        page.grid(row=1, column=0, padx=(8, 0), pady=(4, 8), sticky="nsew")
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(0, weight=1)
        return page

    def _show_chain(self) -> None:
        self.chain_page.lift()

    def _show_effect(self) -> None:
        self.effect_page.lift()

    def _build_main(self) -> None:
        main = ctk.CTkFrame(self, fg_color=BACKGROUND, corner_radius=0)
        main.grid(row=0, column=1, sticky="nsew")
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(1, weight=1)

        toolbar = ctk.CTkFrame(main, fg_color="transparent")
        toolbar.grid(row=0, column=0, padx=16, pady=(14, 4), sticky="ew")
        toolbar.grid_columnconfigure(3, weight=1)
        self.live_switch = ctk.CTkSwitch(toolbar, text="Na żywo", font=ctk.CTkFont(size=13, weight="bold"),
                                         progress_color=theme.GREEN, command=self._live_toggled)
        self.live_switch.select()
        self.live_switch.grid(row=0, column=0, padx=(0, 12))
        self.process_button = ctk.CTkButton(
            toolbar, text="", width=150, height=38, font=ctk.CTkFont(size=14, weight="bold"),
            hover_color=theme.GREEN_HOVER, command=self._process,
        )
        self.process_button.grid(row=0, column=1)

        playback = ctk.CTkFrame(toolbar, fg_color=theme.CARD, corner_radius=8)
        playback.grid(row=0, column=4, padx=(0, 12))
        self.play_buttons = {}
        buttons = [
            (ORIGINAL, "▶ Oryginał", lambda: self._play(ORIGINAL)),
            (RESULT, "▶ Wynik", lambda: self._play(RESULT)),
            (None, "■ Stop", self._stop_playback),
        ]
        for column, (key, text, command) in enumerate(buttons, start=1):
            button = ctk.CTkButton(playback, text=text, width=82, height=30, fg_color=theme.NEUTRAL,
                                   hover_color=theme.NEUTRAL_HOVER, command=command)
            button.grid(row=0, column=column, padx=(6 if column == 1 else 0, 4), pady=5)
            if key is not None:
                self.play_buttons[key] = button
        self.loop_switch = ctk.CTkSwitch(playback, text="Pętla", width=0, switch_width=32, switch_height=16,
                                         font=ctk.CTkFont(size=12), command=self._loop_toggled)
        self.loop_switch.grid(row=0, column=4, padx=(6, 12))
        ctk.CTkButton(toolbar, text="Zapisz…", width=84, height=38, fg_color="transparent",
                      border_width=1, border_color=theme.NEUTRAL, hover_color=theme.NEUTRAL,
                      command=self._save).grid(row=0, column=5, sticky="e")

        self.figure = Figure(figsize=(9, 6), layout="constrained", facecolor=BACKGROUND)
        self.canvas = FigureCanvasTkAgg(self.figure, master=main)
        self.canvas.get_tk_widget().configure(background=BACKGROUND, highlightthickness=0)
        self.canvas.get_tk_widget().grid(row=1, column=0, padx=8, pady=(0, 8), sticky="nsew")
        self.canvas.mpl_connect("draw_event", self._on_canvas_draw)

    def _build_status(self) -> None:
        bar = ctk.CTkFrame(self, height=28, corner_radius=0, fg_color=STATUS_BAR)
        bar.grid(row=1, column=0, columnspan=2, sticky="ew")
        bar.grid_columnconfigure(0, weight=1)
        self.status = ctk.CTkLabel(bar, text=self.source_info, anchor="w", height=28, text_color="gray65")
        self.status.grid(row=0, column=0, padx=12, sticky="ew")
        self.busy_bar = ctk.CTkProgressBar(bar, width=160, height=6, mode="indeterminate")
        self.busy_bar.grid(row=0, column=1, padx=12)
        self._show_progress(False)
        self.busy_widgets = [self.load_button, self.preset_menu, self.live_switch]

    def _bind_shortcuts(self) -> None:
        self.bind_all(f"<{MODIFIER}-o>", lambda _: self._load())
        self.bind_all(f"<{MODIFIER}-s>", lambda _: self._save())
        self.bind_all(f"<{MODIFIER}-Return>", lambda _: self._process())
        self.bind_all("<Escape>", lambda _: self._stop_playback())
        self.bind_all("<Tab>", lambda _: self._toggle_ab())

    def _recording(self) -> bool:
        return self.record_panel.recorder is not None

    def _live(self) -> bool:
        return bool(self.live_switch.get())

    def _set_status(self, text: str | None = None) -> None:
        self.status.configure(text=text or self.source_info)

    def _show_progress(self, visible: bool) -> None:
        if visible:
            self.busy_bar.configure(progress_color=theme.ACCENT, fg_color=theme.TRACK)
            self.busy_bar.start()
        else:
            self.busy_bar.stop()
            self.busy_bar.configure(progress_color=STATUS_BAR, fg_color=STATUS_BAR)

    def _update_controls(self) -> None:
        stale = self.result is not None and self.version != self.result_version
        if not self._live():
            self.process_button.configure(text=f"Przetwórz   {MOD_SYMBOL}↵",
                                          fg_color=theme.ORANGE if stale else theme.GREEN,
                                          hover_color=theme.ORANGE_HOVER if stale else theme.GREEN_HOVER,
                                          state="disabled" if self._recording() else "normal")
            if stale and not self.processing:
                self._set_status("Ustawienia się zmieniły: wynik jest nieaktualny, kliknij „Przetwórz”")
            return
        self.process_button.configure(text="", fg_color="transparent", state="disabled")

    def _live_toggled(self) -> None:
        if self._live() and (self.result is None or self.version != self.result_version):
            self._schedule()
        self._update_controls()

    def _loop_toggled(self) -> None:
        self.player.loop = bool(self.loop_switch.get())

    def _changed(self) -> None:
        self.version += 1
        self.chain_list.update_summaries()
        if self._live():
            self._schedule()
        self._update_controls()

    def _schedule(self) -> None:
        if self.scheduled is None:
            self.scheduled = self.after(LIVE_DELAY_MS, self._live_update)

    def _live_update(self) -> None:
        self.scheduled = None
        if self.signal is not None and not self._recording():
            if self.chain.effects:
                self._start_processing()
            elif self.result is not None:
                if self.playing == RESULT:
                    self._stop_playback()
                self.result = None
                self._draw()
        self._update_controls()

    def _refresh_chain(self, select: int | None = None) -> None:
        if select is not None and self.chain.effects:
            self.selected = min(select, len(self.chain.effects) - 1)
        else:
            self.selected = None
        self.chain_list.show(self.chain.effects, self.selected, self.source_label)
        self.panel.show(None if self.selected is None else self.chain.effects[self.selected])
        if self.selected is None:
            self._show_chain()
        else:
            self.effect_position.configure(text=f"{self.selected + 1} z {len(self.chain.effects)}")

    def _select(self, i: int) -> None:
        if i != self.selected:
            self._refresh_chain(i)
        self._show_effect()

    def _chain_changed(self, select: int | None) -> None:
        self._show_preset(NO_PRESET)
        self._refresh_chain(select)
        self._changed()

    def _toggle_effect(self, i: int) -> None:
        self.chain.effects[i].enabled = not self.chain.effects[i].enabled
        self.after_idle(self._chain_changed, self.selected)

    def _add_effect(self, effect_class) -> None:
        self.chain.add(effect_class(self.sample_rate))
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

    def _preset_names(self) -> list[str]:
        return [NO_PRESET, *PRESETS, *(USER_MARK + name for name in self.user_presets)]

    def _show_preset(self, shown: str) -> None:
        self.preset_menu.configure(values=self._preset_names())
        self.preset_menu.set(shown)
        self.delete_preset_button.configure(state="normal" if shown.startswith(USER_MARK) else "disabled")

    def _load_preset(self, shown: str) -> None:
        self._show_preset(shown)
        if shown == NO_PRESET:
            return
        if shown.startswith(USER_MARK):
            name, presets = shown[len(USER_MARK) :], self.user_presets
        else:
            name, presets = shown, PRESETS
        try:
            self.chain = build_chain(name, self.sample_rate, presets)
        except (KeyError, TypeError, ValueError) as error:
            self._show_preset(NO_PRESET)
            messagebox.showerror("Błąd presetu", f"Nie udało się wczytać presetu „{name}”.\n\n{error}")
            return
        self._refresh_chain(0)
        self._changed()

    def _save_preset(self) -> None:
        if not self.chain.effects:
            messagebox.showwarning("Pusty łańcuch", "Dodaj efekty do łańcucha, zanim zapiszesz preset.")
            return
        name = ctk.CTkInputDialog(title="Zapisz preset", text="Nazwa presetu:").get_input()
        name = (name or "").strip()[:MAX_PRESET_NAME]
        if not name:
            return
        if name in PRESETS:
            messagebox.showwarning("Zajęta nazwa", f"„{name}” to nazwa wbudowanego presetu. Wybierz inną.")
            return
        if name in self.user_presets and not messagebox.askyesno(
            "Nadpisać preset?", f"Preset „{name}” już istnieje. Zastąpić go bieżącym łańcuchem?"
        ):
            return
        presets = {**self.user_presets, name: chain_to_entries(self.chain)}
        try:
            save_user_presets(USER_PRESETS_PATH, presets)
        except OSError as error:
            messagebox.showerror("Błąd zapisu", f"Nie udało się zapisać presetu.\n\n{error}")
            return
        self.user_presets = presets
        self._show_preset(USER_MARK + name)
        self._set_status(f"Zapisano preset „{name}”")

    def _delete_preset(self) -> None:
        shown = self.preset_menu.get()
        if not shown.startswith(USER_MARK):
            return
        name = shown[len(USER_MARK) :]
        if not messagebox.askyesno("Usunąć preset?", f"Usunąć preset „{name}”? Bieżący łańcuch zostanie bez zmian."):
            return
        presets = {k: v for k, v in self.user_presets.items() if k != name}
        try:
            save_user_presets(USER_PRESETS_PATH, presets)
        except OSError as error:
            messagebox.showerror("Błąd zapisu", f"Nie udało się usunąć presetu.\n\n{error}")
            return
        self.user_presets = presets
        self._show_preset(NO_PRESET)
        self._set_status(f"Usunięto preset „{name}”")

    def _set_signal(self, signal, sample_rate: int, name: str) -> None:
        self._stop_playback()
        self.signal = signal
        self.sample_rate = sample_rate
        self.result = None
        channels = "mono" if signal.ndim == 1 else "stereo" if signal.shape[1] == 2 else f"{signal.shape[1]} kanały"
        seconds = len(signal) / sample_rate
        details = f"{sample_rate / 1000:g} kHz   ·   {channels}   ·   {seconds:.2f} s"
        recorded = name == RECORDING_NAME
        self.source_icon.configure(text="MIC" if recorded else "WAV", text_color="white",
                                   fg_color=theme.RED if recorded else theme.ACCENT)
        self.source_name.configure(text=_shorten(name))
        self.source_details.configure(text=details)
        self.source_info = f"{name}   ·   {details}"
        self.source_label = _shorten(name, MAX_SOURCE_LABEL)
        self._set_status()
        self._refresh_chain(self.selected)
        self._draw()
        self._changed()

    def _load(self) -> None:
        if self._recording():
            return
        path = filedialog.askopenfilename(
            initialdir=os.path.join(PROJECT_DIR, "samples"),
            filetypes=[("Pliki dźwiękowe", "*.wav *.flac *.mp3 *.ogg *.aiff *.aif"), ("Wszystkie pliki", "*")],
        )
        if not path:
            return
        try:
            signal, sample_rate = load_audio(path)
        except Exception as error:
            messagebox.showerror("Błąd wczytywania", str(error))
            return
        if len(signal) == 0:
            messagebox.showerror("Błąd wczytywania", f"Plik „{os.path.basename(path)}” jest pusty.")
            return
        self._set_signal(signal, sample_rate, os.path.basename(path))

    def _recording_started(self) -> None:
        self._stop_playback()
        self.version += 1
        for widget in self.busy_widgets:
            widget.configure(state="disabled")
        self._update_controls()
        self._set_status("Nagrywanie… mów do mikrofonu")

    def _recording_progress(self, signal, total_s: float, sample_rate: int) -> None:
        self.figure.clear()
        plot_recording(self.figure, signal, total_s, sample_rate)
        self.canvas.draw_idle()

    def _recorded(self, signal, sample_rate: int) -> None:
        for widget in self.busy_widgets:
            widget.configure(state="normal")
        self._update_controls()
        self._set_status()
        if len(signal) == 0:
            self._draw()
            messagebox.showwarning("Puste nagranie", "Nagranie zostało zatrzymane przed zapisaniem dźwięku.")
            return
        self._set_signal(signal, sample_rate, RECORDING_NAME)

    def _recording_failed(self, error: Exception) -> None:
        messagebox.showerror(
            "Błąd nagrywania",
            "Nie udało się rozpocząć nagrywania. Sprawdź, czy mikrofon jest podłączony i czy aplikacja "
            f"ma do niego dostęp (Ustawienia systemowe → Prywatność → Mikrofon).\n\n{error}",
        )

    def _process(self) -> None:
        if self._recording() or self._live():
            return
        if self.signal is None:
            messagebox.showwarning("Brak nagrania", "Najpierw wczytaj plik WAV lub nagraj dźwięk.")
            return
        if not self.chain.effects:
            messagebox.showwarning("Pusty łańcuch", "Dodaj co najmniej jeden efekt albo wybierz preset.")
            return
        self._start_processing()

    def _start_processing(self) -> None:
        if self.processing:
            return
        for effect in self.chain.effects:
            effect.sample_rate = self.sample_rate
        chain = copy.deepcopy(self.chain)
        signal = self.signal
        version = self.version
        future = Future()

        def work():
            try:
                start = time.perf_counter()
                future.set_result((chain.process(signal), time.perf_counter() - start))
            except Exception as error:
                future.set_exception(error)

        self.processing = True
        self._show_progress(True)
        self._update_controls()
        threading.Thread(target=work, daemon=True).start()
        self._wait(future, version)

    def _wait(self, future: Future, version: int) -> None:
        if not future.done():
            self.after(POLL_MS, self._wait, future, version)
            return
        self.processing = False
        self._show_progress(False)
        if self._recording():
            return
        if version != self.version and self._live():
            self._live_update()
            return
        try:
            result, seconds = future.result()
        except Exception as error:
            self._update_controls()
            messagebox.showerror("Błąd przetwarzania", f"Nie udało się przetworzyć nagrania.\n\n{error}")
            return
        self.result = result
        self.result_version = version
        if self.playing == RESULT and not self.player.swap(result):
            self.player.play(result, self.sample_rate, self.player.seconds, self.player.loop)
        self._update_controls()
        self._set_status(f"{self.source_info}   ·   przetworzono w {seconds:.2f} s")
        self._schedule_redraw()

    def _schedule_redraw(self) -> None:
        if self.redraw_scheduled is not None:
            self.after_cancel(self.redraw_scheduled)
        self.redraw_scheduled = self.after(REDRAW_DELAY_MS, self._redraw_if_changed)

    def _redraw_if_changed(self) -> None:
        self.redraw_scheduled = None
        if self.result is not self.drawn_result and not self._recording():
            self._draw()

    def _draw(self) -> None:
        if self.redraw_scheduled is not None:
            self.after_cancel(self.redraw_scheduled)
            self.redraw_scheduled = None
        self.playheads = []
        self.figure.clear()
        if self.signal is None:
            plot_empty(self.figure)
            self.axes = {"before": (), "after": ()}
        else:
            self.axes = plot_comparison(self.figure, self.signal, self.result, self.sample_rate)
        self.drawn_result = self.result
        if self.playing is not None:
            self._attach_playheads()
        else:
            self.canvas.draw_idle()

    def _play(self, which: str) -> None:
        if self._recording():
            return
        signal = self.signal if which == ORIGINAL else self.result
        if signal is None:
            messagebox.showwarning("Brak nagrania", "Nie ma czego odtworzyć.")
            return
        switching = self.playing not in (None, which) and self.player.active
        try:
            if not (switching and self.player.swap(signal)):
                offset = self.player.seconds if switching else 0.0
                self.player.play(signal, self.sample_rate, offset, loop=bool(self.loop_switch.get()))
        except Exception as error:
            messagebox.showerror("Błąd odtwarzania", f"Nie udało się odtworzyć dźwięku.\n\n{error}")
            return
        self.playing = which
        for key, button in self.play_buttons.items():
            button.configure(fg_color=theme.ACCENT if key == which else theme.NEUTRAL)
        if which == RESULT and self.result is not self.drawn_result:
            self._draw()
        elif switching:
            self._blit_playheads()
        else:
            self._attach_playheads()

    def _toggle_ab(self) -> str:
        if self.playing is not None:
            which = ORIGINAL if self.playing == RESULT else RESULT
        else:
            which = RESULT if self.result is not None else ORIGINAL
        if (self.signal if which == ORIGINAL else self.result) is not None:
            self._play(which)
        return "break"

    def _attach_playheads(self) -> None:
        for line in self.playheads:
            line.remove()
        self.playheads = [ax.axvline(0, color=COLOR_PLAYHEAD, linewidth=1.2, animated=True)
                          for group in ("before", "after") for ax in self.axes[group]]
        self.play_token += 1
        self.canvas.draw()
        self._tick_playhead(self.play_token)

    def _tick_playhead(self, token: int) -> None:
        if token != self.play_token or self.playing is None:
            return
        if not self.player.active:
            self._stop_playback()
            return
        position = self.player.seconds
        for line in self.playheads:
            line.set_xdata([position, position])
        self._blit_playheads()
        self.after(PLAYHEAD_MS, self._tick_playhead, token)

    def _on_canvas_draw(self, _event) -> None:
        self.background = self.canvas.copy_from_bbox(self.figure.bbox)
        self._blit_playheads()

    def _blit_playheads(self) -> None:
        if not self.playheads or self.background is None:
            return
        self.canvas.restore_region(self.background)
        shown = self.axes["before" if self.playing == ORIGINAL else "after"]
        for line in self.playheads:
            if line.axes in shown:
                line.axes.draw_artist(line)
        self.canvas.blit(self.figure.bbox)

    def _stop_playback(self) -> None:
        self.player.stop()
        self.playing = None
        self.play_token += 1
        for button in self.play_buttons.values():
            button.configure(fg_color=theme.NEUTRAL)
        if self.playheads:
            for line in self.playheads:
                line.remove()
            self.playheads = []
            self.canvas.draw_idle()

    def _save(self) -> None:
        if self.result is None:
            messagebox.showwarning("Brak wyniku", "Najpierw przetwórz nagranie.")
            return
        chosen = ctk.StringVar(self, value=SAVE_TYPES[0][0])
        path = filedialog.asksaveasfilename(
            initialdir=os.path.join(PROJECT_DIR, "output"),
            initialfile="wynik",
            filetypes=[(label, f"*{extension}") for label, extension in SAVE_TYPES],
            typevariable=chosen,
        )
        if not path:
            return
        if os.path.splitext(path)[1].lower() not in SAVE_FORMATS:
            path += dict(SAVE_TYPES).get(chosen.get(), SAVE_TYPES[0][1])
        try:
            save_audio(path, self.result, self.sample_rate)
        except Exception as error:
            messagebox.showerror("Błąd zapisu", f"Nie udało się zapisać pliku.\n\n{error}")
            return
        self._set_status(f"Zapisano: {path}")

    def _close(self) -> None:
        self.record_panel.cancel()
        self.player.stop()
        self.destroy()


def run() -> None:
    ctk.set_appearance_mode("dark")
    App().mainloop()
