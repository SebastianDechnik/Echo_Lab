import numpy as np

from audiofx.dsp.delay_line import delay as shift


def decay_length(delay: int, gain: float, floor: float = 1e-3) -> int:
    if gain <= 0.0:
        return delay
    repeats = int(np.ceil(np.log(floor) / np.log(gain)))
    return delay * (repeats + 1)


def feedback_comb(x: np.ndarray, delay: int, gain: float) -> np.ndarray:
    y = x.astype(float)
    for start in range(delay, len(y), delay):
        end = min(start + delay, len(y))
        y[start:end] += gain * y[start - delay : end - delay]
    return y


def schroeder_allpass(x: np.ndarray, delay: int, gain: float) -> np.ndarray:
    return feedback_comb(shift(x, delay) - gain * x, delay, gain)


def first_order_allpass(x: np.ndarray, coeffs: np.ndarray) -> np.ndarray:
    a = np.broadcast_to(coeffs, x.shape).tolist()
    xs = x.tolist()
    y = [0.0] * len(xs)
    x_prev = 0.0
    y_prev = 0.0
    for n, xn in enumerate(xs):
        y_prev = a[n] * xn + x_prev - a[n] * y_prev
        x_prev = xn
        y[n] = y_prev
    return np.array(y)
