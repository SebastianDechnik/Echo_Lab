import numpy as np


def delay(x: np.ndarray, samples: int) -> np.ndarray:
    y = np.zeros_like(x)
    if samples < len(x):
        y[samples:] = x[: len(x) - samples]
    return y


def variable_delay(x: np.ndarray, samples: np.ndarray) -> np.ndarray:
    pos = np.arange(len(x)) - samples
    i0 = np.floor(pos).astype(int)
    frac = pos - i0
    return (1.0 - frac) * _at(x, i0) + frac * _at(x, i0 + 1)


def _at(x: np.ndarray, idx: np.ndarray) -> np.ndarray:
    inside = (idx >= 0) & (idx < len(x))
    return np.where(inside, x[np.clip(idx, 0, len(x) - 1)], 0.0)
