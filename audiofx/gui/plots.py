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


def plot_waveform(ax: Axes, signal: np.ndarray, sample_rate: int, title: str, color: str = COLOR_BEFORE) -> None:
    x = _mono(signal)
    ax.plot(np.arange(len(x)) / sample_rate, x, linewidth=0.5, color=color)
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


def plot_comparison(figure: Figure, before: np.ndarray, after: np.ndarray | None, sample_rate: int) -> None:
    figure.set_facecolor(BACKGROUND)
    (wave_in, wave_out), (spec_in, spec_out) = figure.subplots(2, 2)
    plot_waveform(wave_in, before, sample_rate, "Przebieg: oryginał")
    plot_spectrogram(spec_in, before, sample_rate, "Spektrogram: oryginał")
    for ax in (wave_in, spec_in):
        ax.set_xlim(0, len(before) / sample_rate)
    if after is None:
        _placeholder(wave_out, "Przebieg: wynik")
        _placeholder(spec_out, "Spektrogram: wynik")
        return
    plot_waveform(wave_out, after, sample_rate, "Przebieg: wynik", COLOR_AFTER)
    plot_spectrogram(spec_out, after, sample_rate, "Spektrogram: wynik")
    longest = max(len(before), len(after)) / sample_rate
    for ax in (wave_in, wave_out, spec_in, spec_out):
        ax.set_xlim(0, longest)
