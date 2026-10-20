import numpy as np

from audiofx.effects.base import Effect


class Reverb(Effect):
    name = "Pogłos"

    def __init__(self, sample_rate: int, room_size: float = 0.5, mix: float = 1.0):
        super().__init__(sample_rate, mix)
        self.room_size = room_size

    def _wet(self, x: np.ndarray) -> np.ndarray:
        raise NotImplementedError
