import numpy as np

from audiofx.effects.base import Effect, Param, mix_param


class Reverb(Effect):
    name = "Pogłos"
    params = [
        Param("room_size", "Wielkość pomieszczenia", 0.0, 1.0, 0.5, 0.01),
        mix_param(0.3),
    ]

    def _wet(self, x: np.ndarray) -> np.ndarray:
        raise NotImplementedError
