import numpy as np

from audiofx.effects.base import Effect


class Phaser(Effect):
    name = "Phaser"

    def __init__(self, sample_rate: int, stages: int = 4, rate_hz: float = 0.5, mix: float = 1.0):
        super().__init__(sample_rate, mix)
        self.stages = stages
        self.rate_hz = rate_hz

    def _wet(self, x: np.ndarray) -> np.ndarray:
        raise NotImplementedError
