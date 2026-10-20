import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure

DYNAMIC_RANGE_DB = 90


def _mono(signal: np.ndarray) -> np.ndarray:
    return signal if signal.ndim == 1 else signal.mean(axis=1)


def plot_waveform(ax: Axes, signal: np.ndarray, sample_rate: int, title: str) -> None:
    x = _mono(signal)
    ax.plot(np.arange(len(x)) / sample_rate, x, linewidth=0.5)
    ax.set_title(title)
    ax.set_xlabel("Czas [s]")
    ax.set_ylabel("Amplituda")
    ax.set_ylim(-1.05, 1.05)


def plot_spectrogram(ax: Axes, signal: np.ndarray, sample_rate: int, title: str) -> None:
    with np.errstate(divide="ignore"):
        spec, _, _, image = ax.specgram(_mono(signal), NFFT=1024, Fs=sample_rate, noverlap=512, cmap="magma")
        top = 10 * np.log10(spec.max()) if spec.max() > 0 else 0.0
    image.set_clim(top - DYNAMIC_RANGE_DB, top)
    image.set_cmap(image.get_cmap().with_extremes(bad="black", under="black"))
    ax.set_title(title)
    ax.set_xlabel("Czas [s]")
    ax.set_ylabel("Częstotliwość [Hz]")


def plot_comparison(figure: Figure, before: np.ndarray, after: np.ndarray | None, sample_rate: int) -> None:
    (wave_in, wave_out), (spec_in, spec_out) = figure.subplots(2, 2, sharex=True)
    plot_waveform(wave_in, before, sample_rate, "Przebieg: oryginał")
    plot_spectrogram(spec_in, before, sample_rate, "Spektrogram: oryginał")
    if after is not None:
        plot_waveform(wave_out, after, sample_rate, "Przebieg: wynik")
        plot_spectrogram(spec_out, after, sample_rate, "Spektrogram: wynik")
    longest = max(len(before), 0 if after is None else len(after))
    wave_in.set_xlim(0, longest / sample_rate)
