import numpy as np

from audiofx.effects.base import Effect


class Tremolo(Effect):
    name = "Tremolo"

    def __init__(self, sample_rate: int, rate_hz: float = 5.0, depth: float = 0.5, mix: float = 1.0):
        super().__init__(sample_rate, mix)
        self.rate_hz = rate_hz
        self.depth = depth

    def _wet(self, x: np.ndarray) -> np.ndarray:
        raise NotImplementedError
