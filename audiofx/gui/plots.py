import numpy as np
from matplotlib import colormaps, mlab
from matplotlib.axes import Axes
from matplotlib.figure import Figure

DYNAMIC_RANGE_DB = 60
NFFT = 2048
MAX_COLUMNS = 800
FREQ_ROWS = 256
MIN_FREQ_HZ = 30.0
FREQ_TICKS_HZ = (50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000)
BACKGROUND = "#242424"
PANEL = "#1b1b1b"
FOREGROUND = "#d6d6d6"
GRID = "#3a3a3a"
MUTED = "#6e6e6e"
COLOR_BEFORE = "#4a9fe0"
COLOR_AFTER = "#f0a04b"
COLOR_RECORDING = "#d1463f"
COLOR_PLAYHEAD = "#ffffff"
LIVE_BINS = 1000
UNLIMITED_VIEW_S = 10.0
UNLIMITED_GROWTH = 1.25
WAVE_BINS = 700


def _mono(signal: np.ndarray) -> np.ndarray:
    return signal if signal.ndim == 1 else signal.mean(axis=1)


def _style(ax: Axes, title: str) -> None:
    ax.set_facecolor(PANEL)
    ax.set_title(title, color=FOREGROUND, fontsize=10, loc="left")
    ax.tick_params(colors=FOREGROUND, labelsize=8)
    ax.xaxis.label.set_color(FOREGROUND)
    ax.yaxis.label.set_color(FOREGROUND)
    for spine in ax.spines.values():
        spine.set_color(GRID)


def _envelope(x: np.ndarray, step: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    blocks = x[: len(x) // step * step].reshape(-1, step)
    low, high = blocks.min(axis=1), blocks.max(axis=1)
    if len(blocks):
        low, high = np.minimum(low, np.r_[high[0], high[:-1]]), np.maximum(high, np.r_[low[0], low[:-1]])
    return np.arange(len(blocks)) * step, low, high


def plot_waveform(ax: Axes, signal: np.ndarray, sample_rate: int, title: str, color: str = COLOR_BEFORE) -> None:
    x = _mono(signal)
    if len(x) < 2 * WAVE_BINS:
        ax.plot(np.arange(len(x)) / sample_rate, x, linewidth=0.6, color=color)
    else:
        start, low, high = _envelope(x, len(x) // WAVE_BINS)
        ax.fill_between(start / sample_rate, low, high, color=color, linewidth=0, step="post")
    ax.grid(color=GRID, linewidth=0.5)
    ax.set_xlabel("Czas [s]")
    ax.set_ylabel("Amplituda")
    ax.set_ylim(-1.05, 1.05)
    _style(ax, title)


def _hz_label(value: float) -> str:
    return f"{value / 1000:g}k" if value >= 1000 else f"{value:g}"


def plot_spectrogram(ax: Axes, signal: np.ndarray, sample_rate: int, title: str) -> None:
    x = _mono(signal)
    if len(x) < 2 * NFFT:
        x = np.concatenate((x, np.zeros(2 * NFFT - len(x))))
    hop = min(NFFT, max(NFFT // 4, len(x) // MAX_COLUMNS))
    spec, freqs, times = mlab.specgram(x, NFFT=NFFT, Fs=sample_rate, noverlap=NFFT - hop)
    edges = np.geomspace(MIN_FREQ_HZ, sample_rate / 2, FREQ_ROWS + 1)
    lo = np.clip(np.round(edges[:-1] / freqs[1]).astype(int), 0, len(freqs) - 1)
    hi = np.clip(np.maximum(lo + 1, np.round(edges[1:] / freqs[1]).astype(int)), 1, len(freqs))
    total = np.vstack((np.zeros(spec.shape[1]), np.cumsum(spec, axis=0)))
    with np.errstate(divide="ignore"):
        db = 10 * np.log10((total[hi] - total[lo]) / (hi - lo)[:, None])
    finite = db[np.isfinite(db)]
    top = finite.max() if finite.size else 0.0
    cmap = colormaps["magma"].with_extremes(bad="black", under="black")
    half_hop = (times[1] - times[0]) / 2 if len(times) > 1 else NFFT / sample_rate / 2
    extent = (times[0] - half_hop, times[-1] + half_hop, np.log10(MIN_FREQ_HZ), np.log10(sample_rate / 2))
    ax.imshow(np.ma.masked_invalid(db), origin="lower", aspect="auto", extent=extent, cmap=cmap,
              vmin=top - DYNAMIC_RANGE_DB, vmax=top, interpolation="antialiased")
    ticks = [f for f in FREQ_TICKS_HZ if MIN_FREQ_HZ <= f <= sample_rate / 2]
    ax.set_yticks(np.log10(ticks), [_hz_label(f) for f in ticks])
    ax.set_xlabel("Czas [s]")
    ax.set_ylabel("Częstotliwość [Hz]")
    _style(ax, title)


def _placeholder(ax: Axes, title: str) -> None:
    ax.text(0.5, 0.5, "Kliknij „Przetwórz”", ha="center", va="center", color=MUTED, fontsize=12, transform=ax.transAxes)
    ax.set_xticks([])
    ax.set_yticks([])
    _style(ax, title)


def plot_empty(figure: Figure) -> None:
    figure.set_facecolor(BACKGROUND)
    figure.text(0.5, 0.54, "Wczytaj plik dźwiękowy lub nagraj dźwięk", ha="center", va="center", color=FOREGROUND,
                fontsize=16)
    figure.text(0.5, 0.47, "Tutaj pojawią się przebiegi i spektrogramy przed i po przetworzeniu",
                ha="center", va="center", color=MUTED, fontsize=11)


def plot_recording(figure: Figure, signal: np.ndarray, total_s: float | None, sample_rate: int) -> None:
    figure.set_facecolor(BACKGROUND)
    ax = figure.subplots()
    x = _mono(signal)
    now = len(x) / sample_rate
    span = total_s or max(UNLIMITED_VIEW_S, now * UNLIMITED_GROWTH)
    start, low, high = _envelope(x, max(1, round(span * sample_rate) // LIVE_BINS))
    if len(start):
        ax.fill_between(start / sample_rate, low, high, color=COLOR_RECORDING, linewidth=0, step="post")
    ax.axvline(now, color=FOREGROUND, linewidth=1)
    ax.axhline(0, color=GRID, linewidth=0.8)
    ax.grid(color=GRID, linewidth=0.5)
    ax.set_xlim(0, span)
    ax.set_ylim(-1.05, 1.05)
    ax.set_xlabel("Czas [s]")
    ax.set_ylabel("Amplituda")
    _style(ax, f"Nagrywanie: {now:.1f} s" + (f" z {total_s:g} s" if total_s else ""))


def plot_comparison(figure: Figure, before: np.ndarray, after: np.ndarray | None,
                    sample_rate: int) -> dict[str, tuple[Axes, ...]]:
    figure.set_facecolor(BACKGROUND)
    (wave_in, wave_out), (spec_in, spec_out) = figure.subplots(2, 2)
    plot_waveform(wave_in, before, sample_rate, "Oryginał: przebieg")
    plot_spectrogram(spec_in, before, sample_rate, "Oryginał: spektrogram")
    wave_in.set_xlabel("")
    for ax in (wave_in, spec_in):
        ax.set_xlim(0, len(before) / sample_rate)
    if after is None:
        _placeholder(wave_out, "Wynik: przebieg")
        _placeholder(spec_out, "Wynik: spektrogram")
        return {"before": (wave_in, spec_in), "after": ()}
    plot_waveform(wave_out, after, sample_rate, "Wynik: przebieg", COLOR_AFTER)
    plot_spectrogram(spec_out, after, sample_rate, "Wynik: spektrogram")
    wave_out.set_xlabel("")
    wave_out.set_ylabel("")
    spec_out.set_ylabel("")
    longest = max(len(before), len(after)) / sample_rate
    for ax in (wave_in, wave_out, spec_in, spec_out):
        ax.set_xlim(0, longest)
    return {"before": (wave_in, spec_in), "after": (wave_out, spec_out)}
