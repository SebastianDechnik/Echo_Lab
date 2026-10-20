import numpy as np

from audiofx.effects.base import Effect


class Delay(Effect):
    name = "Opóźnienie"

    def __init__(self, sample_rate: int, delay_ms: float = 300.0, gain: float = 0.7, mix: float = 1.0):
        super().__init__(sample_rate, mix)
        self.delay_ms = delay_ms
        self.gain = gain

    def _wet(self, x: np.ndarray) -> np.ndarray:
        raise NotImplementedError
