import customtkinter as ctk
import numpy as np

from audiofx.audio.device import Recorder
from audiofx.gui import theme

DURATIONS_S = {"3 s": 3, "5 s": 5, "10 s": 10, "30 s": 30, "∞": None}
UNLIMITED_S = 600
SAMPLE_RATE = 44100
POLL_MS = 40
PULSE_TICKS = 12
PLOT_TICKS = 5
FLOOR_DB = -60.0
LEVEL_DECAY = 0.85
LOUD = 0.5
CLIPPING = 0.99


def _meter(level: float) -> float:
    if level <= 0.0:
        return 0.0
    return float(np.clip((20 * np.log10(level) - FLOOR_DB) / -FLOOR_DB, 0.0, 1.0))


class RecordPanel(ctk.CTkFrame):
    def __init__(self, master, on_open, on_start, on_progress, on_done, on_error):
        super().__init__(master, fg_color="transparent")
        self.on_open = on_open
        self.on_start = on_start
        self.on_progress = on_progress
        self.on_done = on_done
        self.on_error = on_error
        self.recorder = None
        self.shown_level = 0.0
        self.grid_columnconfigure(0, weight=1)
        self._build_idle()
        self._build_active()
        self.idle.grid(row=0, column=0, sticky="ew")

    def _build_idle(self) -> None:
        self.idle = ctk.CTkFrame(self, fg_color="transparent")
        self.idle.grid_columnconfigure((0, 1), weight=1, uniform="action")
        self.open_button = ctk.CTkButton(self.idle, text="Otwórz plik", width=0, height=32, fg_color=theme.NEUTRAL,
                                         hover_color=theme.NEUTRAL_HOVER, command=self.on_open)
        self.open_button.grid(row=0, column=0, padx=(0, 4), sticky="ew")
        self.record_button = ctk.CTkButton(self.idle, text="●  Nagraj", width=0, height=32, fg_color=theme.RED,
                                           hover_color=theme.RED_HOVER, command=self._start)
        self.record_button.grid(row=0, column=1, padx=(4, 0), sticky="ew")
        length = ctk.CTkFrame(self.idle, fg_color="transparent")
        length.grid(row=1, column=0, columnspan=2, pady=(10, 0), sticky="ew")
        length.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(length, text="Długość", font=ctk.CTkFont(size=11), text_color=theme.MUTED).grid(
            row=0, column=0, padx=(0, 10), sticky="w"
        )
        self.durations = ctk.CTkSegmentedButton(length, values=list(DURATIONS_S), height=26,
                                                font=ctk.CTkFont(size=11))
        self.durations.set("5 s")
        self.durations.grid(row=0, column=1, sticky="ew")

    def _build_active(self) -> None:
        self.active = ctk.CTkFrame(self, fg_color=theme.RECORDING_CARD, corner_radius=8)
        self.active.grid_columnconfigure(1, weight=1)
        self.dot = ctk.CTkLabel(self.active, text="●", text_color=theme.RED, width=16,
                                font=ctk.CTkFont(size=16))
        self.dot.grid(row=0, column=0, padx=(12, 4), pady=(10, 0))
        ctk.CTkLabel(self.active, text="Nagrywanie", font=ctk.CTkFont(size=14, weight="bold"), anchor="w").grid(
            row=0, column=1, pady=(10, 0), sticky="w"
        )
        self.time_label = ctk.CTkLabel(self.active, text="", font=ctk.CTkFont(size=13, family="Menlo"))
        self.time_label.grid(row=0, column=2, padx=12, pady=(10, 0))
        self.progress = ctk.CTkProgressBar(self.active, height=6, progress_color=theme.RED, fg_color=theme.TRACK)
        self.progress.grid(row=1, column=0, columnspan=3, padx=12, pady=(8, 0), sticky="ew")

        ctk.CTkLabel(self.active, text="Poziom", font=ctk.CTkFont(size=11), text_color=theme.MUTED).grid(
            row=2, column=0, columnspan=3, padx=12, pady=(8, 0), sticky="w"
        )
        self.level = ctk.CTkProgressBar(self.active, height=10, progress_color=theme.GREEN, fg_color=theme.TRACK)
        self.level.grid(row=3, column=0, columnspan=3, padx=12, sticky="ew")
        ctk.CTkButton(self.active, text="■ Zatrzymaj", height=30, fg_color=theme.NEUTRAL,
                      hover_color=theme.NEUTRAL_HOVER, command=self._finish).grid(
            row=4, column=0, columnspan=3, padx=12, pady=(10, 12), sticky="ew"
        )

    def set_enabled(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        self.record_button.configure(state=state)
        self.durations.configure(state=state)

    def _start(self) -> None:
        self.total_s = DURATIONS_S[self.durations.get()]
        try:
            self.recorder = Recorder(self.total_s or UNLIMITED_S, SAMPLE_RATE)
            self.recorder.start()
        except Exception as error:
            self.recorder = None
            self.on_error(error)
            return
        self.shown_level = 0.0
        if self.total_s is None:
            self.progress.configure(mode="indeterminate")
            self.progress.start()
        else:
            self.progress.configure(mode="determinate")
        self.idle.grid_remove()
        self.active.grid(row=0, column=0, sticky="ew")
        self.on_start()
        self._tick(0)

    def _tick(self, count: int) -> None:
        recorder = self.recorder
        if recorder is None:
            return
        if not recorder.recording:
            self._finish()
            return
        if self.total_s is None:
            self.time_label.configure(text=f"{recorder.seconds:.1f} s")
        else:
            self.time_label.configure(text=f"{recorder.seconds:4.1f} / {self.total_s:.0f} s")
            self.progress.set(recorder.progress)
        self.shown_level = max(_meter(recorder.level), self.shown_level * LEVEL_DECAY)
        self.level.set(self.shown_level)
        loudness = theme.RED if recorder.level >= CLIPPING else theme.ORANGE if recorder.level >= LOUD else theme.GREEN
        self.level.configure(progress_color=loudness)
        pulse_on = count // PULSE_TICKS % 2 == 0
        self.dot.configure(text_color=theme.RED if pulse_on else theme.RECORDING_CARD)
        if count % PLOT_TICKS == 0:
            self.on_progress(recorder.data, self.total_s, recorder.sample_rate)
        self.after(POLL_MS, self._tick, count + 1)

    def _finish(self) -> None:
        recorder, self.recorder = self.recorder, None
        if recorder is None:
            return
        signal = recorder.stop()
        self.progress.stop()
        self.active.grid_remove()
        self.idle.grid(row=0, column=0, sticky="ew")
        self.on_done(signal, recorder.sample_rate)

    def cancel(self) -> None:
        if self.recorder is not None:
            self.recorder.stop()
            self.recorder = None
