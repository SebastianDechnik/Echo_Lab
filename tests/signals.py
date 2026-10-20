import numpy as np


def impulse(n: int = 44100) -> np.ndarray:
    x = np.zeros(n)
    x[0] = 1.0
    return x


def sine(freq: float = 440.0, seconds: float = 1.0, sample_rate: int = 44100) -> np.ndarray:
    t = np.arange(int(seconds * sample_rate)) / sample_rate
    return np.sin(2 * np.pi * freq * t)


def noise(n: int = 44100, seed: int = 0) -> np.ndarray:
    return np.random.default_rng(seed).uniform(-1.0, 1.0, n)
