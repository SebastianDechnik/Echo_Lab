import numpy as np

from audiofx.effects.base import Effect


class Flanger(Effect):
    name = "Flanger"

    def __init__(self, sample_rate: int, depth: float = 0.5, rate_hz: float = 0.25, mix: float = 1.0):
        super().__init__(sample_rate, mix)
        self.depth = depth
        self.rate_hz = rate_hz

    def _wet(self, x: np.ndarray) -> np.ndarray:
        raise NotImplementedError
