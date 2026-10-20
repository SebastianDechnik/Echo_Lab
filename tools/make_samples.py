import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from audiofx.audio.files import save_wav
from tests.signals import noise, sine

FS = 44100
SAMPLES_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "samples")


def fade(x: np.ndarray, ms: float = 10.0) -> np.ndarray:
    n = min(int(ms * FS / 1000), len(x) // 2)
    ramp = np.linspace(0.0, 1.0, n)
    y = x.copy()
    y[:n] *= ramp
    y[len(y) - n :] *= ramp[::-1]
    return y


def silence(seconds: float) -> np.ndarray:
    return np.zeros(int(seconds * FS))


def place(total: np.ndarray, sound: np.ndarray, at_s: float) -> None:
    i = int(at_s * FS)
    end = min(i + len(sound), len(total))
    total[i:end] += sound[: end - i]


def pluck(freq: float, seconds: float = 0.4, decay: float = 12.0) -> np.ndarray:
    t = np.arange(int(seconds * FS)) / FS
    return np.exp(-t * decay) * np.sin(2 * np.pi * freq * t)


def kick() -> np.ndarray:
    t = np.arange(int(0.3 * FS)) / FS
    freq = 50 + 100 * np.exp(-t * 30)
    return np.exp(-t * 12) * np.sin(2 * np.pi * np.cumsum(freq) / FS)


def hihat(seed: int) -> np.ndarray:
    t = np.arange(int(0.08 * FS)) / FS
    return 0.4 * np.exp(-t * 60) * noise(len(t), seed)


def snare(seed: int) -> np.ndarray:
    t = np.arange(int(0.2 * FS)) / FS
    return np.exp(-t * 20) * (0.6 * noise(len(t), seed) + 0.4 * np.sin(2 * np.pi * 190 * t))


def sweep(f0: float, f1: float, seconds: float) -> np.ndarray:
    t = np.arange(int(seconds * FS)) / FS
    k = np.log(f1 / f0) / seconds
    return np.sin(2 * np.pi * f0 * (np.exp(k * t) - 1) / k)


def tones() -> np.ndarray:
    y = silence(2.0)
    for at, freq in ((0.0, 440.0), (0.6, 554.37), (1.2, 659.25)):
        place(y, 0.8 * pluck(freq), at)
    return y


def impulse_file() -> np.ndarray:
    y = silence(2.0)
    y[int(0.1 * FS)] = 0.9
    return y


def clicks() -> np.ndarray:
    y = silence(3.0)
    for k in range(6):
        y[int((0.1 + 0.5 * k) * FS)] = 0.9
    return y


def chord() -> np.ndarray:
    notes = (261.63, 329.63, 392.0)
    return fade(sum(0.25 * sine(f, 3.0, FS) for f in notes), 50)


def chord_stereo() -> np.ndarray:
    left = fade(0.3 * sine(261.63, 3.0, FS) + 0.3 * sine(392.0, 3.0, FS), 50)
    right = fade(0.3 * sine(329.63, 3.0, FS) + 0.3 * sine(493.88, 3.0, FS), 50)
    return np.stack((left, right), axis=1)


def melody() -> np.ndarray:
    notes = (261.63, 293.66, 329.63, 349.23, 392.0, 440.0, 493.88, 523.25)
    y = silence(4.5)
    for k, freq in enumerate(notes):
        place(y, 0.6 * pluck(freq, 0.5, 6.0), 0.5 * k)
    return y


def beat() -> np.ndarray:
    step = 0.25
    y = silence(16 * step + 0.5)
    for k in range(16):
        if k % 4 == 0:
            place(y, 0.8 * kick(), k * step)
        if k % 8 == 4:
            place(y, 0.6 * snare(k), k * step)
        place(y, hihat(100 + k), k * step)
    return 0.8 * y / np.abs(y).max()


SAMPLES = {
    "tony.wav": tones,
    "sinus_440.wav": lambda: fade(0.6 * sine(440.0, 3.0, FS)),
    "sinus_100.wav": lambda: fade(0.6 * sine(100.0, 3.0, FS)),
    "akord_C.wav": chord,
    "akord_stereo.wav": chord_stereo,
    "szum.wav": lambda: fade(0.4 * noise(4 * FS)),
    "impuls.wav": impulse_file,
    "klikniecia.wav": clicks,
    "sweep.wav": lambda: fade(0.5 * sweep(50.0, 15000.0, 5.0)),
    "melodia.wav": melody,
    "rytm.wav": beat,
}


def main() -> None:
    os.makedirs(SAMPLES_DIR, exist_ok=True)
    for name, make in SAMPLES.items():
        signal = make()
        save_wav(os.path.join(SAMPLES_DIR, name), signal, FS)
        print(f"{name:20s} {len(signal) / FS:4.1f} s  max {np.abs(signal).max():.2f}")


if __name__ == "__main__":
    main()
