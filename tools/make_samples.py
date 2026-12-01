import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from audiofx.audio.files import save_audio
from tests.signals import noise

FS = 44100
PEAK = 0.7
SAMPLES_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "samples")

E2, A2, D3, G3, B3, E4 = 82.41, 110.0, 146.83, 196.0, 246.94, 329.63
CHORDS = {
    "Em": (E2, 123.47, 164.81, G3, B3, E4),
    "C": (130.81, 164.81, G3, 261.63, E4),
    "G": (98.0, 123.47, 146.83, G3, 293.66, 392.0),
    "D": (D3, 220.0, 293.66, 369.99),
}
RELEASE_S = 0.08


def seconds(n: float) -> int:
    return int(round(n * FS))


def silence(length_s: float, channels: int = 1) -> np.ndarray:
    return np.zeros(seconds(length_s)) if channels == 1 else np.zeros((seconds(length_s), channels))


def place(total: np.ndarray, sound: np.ndarray, at_s: float) -> None:
    i = seconds(at_s)
    end = min(i + len(sound), len(total))
    total[i:end] += sound[: end - i]


def fade(x: np.ndarray, ms: float = 10.0) -> np.ndarray:
    n = min(seconds(ms / 1000), len(x) // 2)
    ramp = np.linspace(0.0, 1.0, n)
    y = x.copy()
    y[:n] = (y[:n].T * ramp).T
    y[len(y) - n :] = (y[len(y) - n :].T * ramp[::-1]).T
    return y


def normalize(x: np.ndarray, peak: float = PEAK) -> np.ndarray:
    return peak * x / np.abs(x).max()


def smooth(x: np.ndarray, width: int) -> np.ndarray:
    return np.convolve(x, np.ones(width) / width, mode="same")


def highpass(x: np.ndarray) -> np.ndarray:
    return np.diff(x, prepend=0.0)


def release(x: np.ndarray, release_s: float = RELEASE_S) -> np.ndarray:
    n = min(seconds(release_s), len(x))
    y = x.copy()
    y[len(y) - n :] *= np.linspace(1.0, 0.0, n)
    return y


def string(freq: float, length_s: float, decay: float = 0.996, brightness: int = 2, seed: int = 0) -> np.ndarray:
    period = max(2, int(round(FS / freq)))
    y = np.zeros(seconds(length_s) + period + 1)
    burst = smooth(noise(period, seed), brightness)
    y[:period] = burst - burst.mean()
    for start in range(period, len(y), period):
        end = min(start + period, len(y))
        previous = y[start - period : end - period]
        before = y[start - period - 1 : end - period - 1] if start > period else np.r_[0.0, previous[:-1]]
        y[start:end] = decay * 0.5 * (previous + before)
    return release(y[: seconds(length_s)])


def power_chord(root: float, length_s: float, muted: bool, seed: int) -> np.ndarray:
    decay = 0.985 if muted else 0.997
    voices = [string(f, length_s, decay, 1, seed + k) for k, f in enumerate((root, root * 1.5, root * 2))]
    y = sum(voices)
    if muted:
        y *= np.exp(-np.arange(len(y)) / FS * 9)
    return y


def guitar_riff() -> np.ndarray:
    beat = 60 / 110
    riff = [
        (0.0, E2, 0.5, True), (0.5, E2, 0.5, True), (1.0, 98.0, 1.0, False), (2.0, A2, 0.5, True),
        (2.5, A2, 0.5, True), (3.0, 116.54, 0.5, False), (3.5, A2, 0.5, False),
        (4.0, E2, 0.5, True), (4.5, E2, 0.5, True), (5.0, 98.0, 1.0, False), (6.0, 73.42, 2.0, False),
    ]
    y = silence(8 * beat + 1.2)
    for k, (at, root, length, muted) in enumerate(riff):
        place(y, power_chord(root, length * beat + (0.05 if muted else 0.6), muted, 10 * k), at * beat)
    return fade(normalize(y))


def strum(chord: tuple[float, ...], length_s: float, seed: int, spread_ms: float = 14.0) -> np.ndarray:
    y = silence(length_s + 0.2)
    for k, freq in enumerate(chord):
        place(y, 0.8 ** (len(chord) - k) * string(freq, length_s, 0.998, 3, seed + k), k * spread_ms / 1000)
    return y


def guitar_chords() -> np.ndarray:
    bar = 1.6
    names = ("Em", "C", "G", "D")
    y = silence(4 * bar + 2.0, channels=2)
    for k, name in enumerate(names):
        for half in range(2):
            last = k == len(names) - 1 and half == 1
            length = 1.8 if last else bar / 2 + 0.1
            gain = 1.0 if half == 0 else 0.6
            left = strum(CHORDS[name], length, 100 + 10 * k + half, 13.0)
            right = strum(CHORDS[name], length, 200 + 10 * k + half, 17.0)
            place(y, gain * np.stack((left, 0.85 * right), axis=1), k * bar + half * bar / 2)
    return fade(normalize(y))


def kick() -> np.ndarray:
    t = np.arange(seconds(0.45)) / FS
    freq = 45 + 110 * np.exp(-t * 35)
    body = np.exp(-t * 7) * np.sin(2 * np.pi * np.cumsum(freq) / FS)
    click = 0.3 * np.exp(-t * 400) * highpass(noise(len(t), 1))
    return body + click


def snare(seed: int) -> np.ndarray:
    t = np.arange(seconds(0.3)) / FS
    tone = 0.5 * np.exp(-t * 25) * (np.sin(2 * np.pi * 185 * t) + 0.5 * np.sin(2 * np.pi * 330 * t))
    rattle = 0.9 * np.exp(-t * 16) * smooth(highpass(noise(len(t), seed)), 2)
    return tone + rattle


def hihat(seed: int, open_hat: bool = False) -> np.ndarray:
    t = np.arange(seconds(0.5 if open_hat else 0.09)) / FS
    return 0.35 * np.exp(-t * (7 if open_hat else 55)) * highpass(highpass(noise(len(t), seed)))


def drums() -> np.ndarray:
    step = 60 / 100 / 2
    y = silence(16 * step + 0.8)
    kicks, snares = {0, 3, 5, 8, 11, 13}, {4, 12}
    for k in range(16):
        if k in kicks:
            place(y, kick(), k * step)
        if k in snares:
            place(y, snare(300 + k), k * step)
        place(y, hihat(400 + k, open_hat=k == 15) * (1.0 if k % 2 == 0 else 0.6), k * step)
    place(y, 0.6 * snare(350), 14.5 * step)
    return fade(normalize(y, 0.8))


def saw(freq: float, length_s: float, brightness_decay: float) -> np.ndarray:
    t = np.arange(seconds(length_s)) / FS
    y = np.zeros(len(t))
    for k in range(1, int(8000 / freq) + 1):
        y += np.sin(2 * np.pi * k * freq * t) / k * np.exp(-t * brightness_decay * (k - 1) * 0.35)
    return y


def synth_arpeggio() -> np.ndarray:
    step = 60 / 120 / 4
    chords = [(220.0, 261.63, 329.63), (174.61, 220.0, 261.63), (261.63, 329.63, 392.0), (196.0, 246.94, 293.66)]
    y = silence(16 * 4 * step + 1.0)
    for c, chord in enumerate(chords):
        pattern = [chord[0], chord[1], chord[2], chord[1] * 2, chord[2], chord[1], chord[0] * 2, chord[2]]
        for k in range(16):
            at = (c * 16 + k) * step
            freq = pattern[k % len(pattern)]
            note = saw(freq, 0.3, 18.0) * np.exp(-np.arange(seconds(0.3)) / FS * 9)
            place(y, 0.5 * note, at)
        bass = saw(chord[0] / 2, 16 * step, 3.0) * np.exp(-np.arange(seconds(16 * step)) / FS * 1.5)
        place(y, 0.6 * fade(bass, 20), c * 16 * step)
    return fade(normalize(y))


def piano_note(freq: float, length_s: float, seed: int) -> np.ndarray:
    t = np.arange(seconds(length_s)) / FS
    y = np.zeros(len(t))
    for k in range(1, 13):
        partial = k * freq * np.sqrt(1 + 0.0004 * k * k)
        if partial > FS / 2.2:
            break
        y += np.sin(2 * np.pi * partial * t) * np.exp(-t * (0.8 + 0.6 * k)) / k ** 1.3
    hammer = 0.15 * np.exp(-t * 300) * smooth(noise(len(t), seed), 4)
    return (y + hammer) * np.clip(t / 0.003, 0, 1)


def piano() -> np.ndarray:
    beat = 60 / 84
    melody = [(0, 523.25), (1, 493.88), (2, 440.0), (3, 392.0), (4, 440.0), (5, 523.25), (6, 587.33), (7, 523.25)]
    chords = [(0, (130.81, 196.0, 261.63)), (2, (110.0, 164.81, 220.0)), (4, (87.31, 130.81, 174.61)),
              (6, (98.0, 146.83, 196.0))]
    y = silence(8 * beat + 2.0)
    for at, freq in melody:
        place(y, 0.5 * piano_note(freq, 2.0, int(freq)), at * beat)
    for at, chord in chords:
        for k, freq in enumerate(chord):
            place(y, 0.35 * piano_note(freq, 3.0, int(freq) + k), at * beat + 0.012 * k)
    return fade(normalize(y))


SAMPLES = {
    "gitara_riff.wav": guitar_riff,
    "gitara_akordy.wav": guitar_chords,
    "perkusja.wav": drums,
    "syntezator.wav": synth_arpeggio,
    "pianino.wav": piano,
}


def main() -> None:
    os.makedirs(SAMPLES_DIR, exist_ok=True)
    for name, make in SAMPLES.items():
        signal = make()
        save_audio(os.path.join(SAMPLES_DIR, name), signal, FS)
        channels = "stereo" if signal.ndim == 2 else "mono"
        print(f"{name:20s} {len(signal) / FS:4.1f} s  {channels:6s}  max {np.abs(signal).max():.2f}")


if __name__ == "__main__":
    main()
