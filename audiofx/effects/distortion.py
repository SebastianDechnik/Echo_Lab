import numpy as np

from audiofx.effects.base import Effect


class Distortion(Effect):
    name = "Przester"

    def __init__(self, sample_rate: int, drive: float = 10.0, mix: float = 1.0):
        super().__init__(sample_rate, mix)
        self.drive = drive

    def _wet(self, x: np.ndarray) -> np.ndarray:
        raise NotImplementedError
