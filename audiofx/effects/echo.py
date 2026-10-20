import numpy as np

from audiofx.effects.base import Effect


class Echo(Effect):
    name = "Echo"

    def __init__(self, sample_rate: int, delay_ms: float = 300.0, feedback: float = 0.5, mix: float = 1.0):
        super().__init__(sample_rate, mix)
        self.delay_ms = delay_ms
        self.feedback = feedback

    def _wet(self, x: np.ndarray) -> np.ndarray:
        raise NotImplementedError
