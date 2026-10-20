import numpy as np


def feedback_comb(x: np.ndarray, delay: int, gain: float) -> np.ndarray:
    raise NotImplementedError


def schroeder_allpass(x: np.ndarray, delay: int, gain: float) -> np.ndarray:
    raise NotImplementedError


def first_order_allpass(x: np.ndarray, coeffs: np.ndarray) -> np.ndarray:
    raise NotImplementedError
