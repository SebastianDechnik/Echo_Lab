import numpy as np


def lfo(n: int, rate_hz: float, sample_rate: int, phase: float = 0.0) -> np.ndarray:
    t = np.arange(n) / sample_rate
    return 0.5 + 0.5 * np.sin(2 * np.pi * rate_hz * t + phase)
