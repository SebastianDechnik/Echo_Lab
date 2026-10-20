import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure

DYNAMIC_RANGE_DB = 90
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


def plot_spectrogram(ax: Axes, signal: np.ndarray, sample_rate: int, title: str) -> None:
    with np.errstate(divide="ignore"):
        spec, _, _, image = ax.specgram(_mono(signal), NFFT=1024, Fs=sample_rate, noverlap=512, cmap="magma")
        top = 10 * np.log10(spec.max()) if spec.max() > 0 else 0.0
    image.set_clim(top - DYNAMIC_RANGE_DB, top)
    image.set_cmap(image.get_cmap().with_extremes(bad="black", under="black"))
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
