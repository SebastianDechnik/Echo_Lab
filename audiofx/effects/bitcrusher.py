import numpy as np

from audiofx.effects.base import Effect, Param, mix_param


class Bitcrusher(Effect):
    name = "Bitcrusher"
    params = [
        Param("bits", "Liczba bitów", 1, 16, 8, 1),
        Param("downsample", "Stopień redukcji", 1, 50, 4, 1),
        mix_param(1.0),
    ]

    def _wet(self, x: np.ndarray) -> np.ndarray:
        raise NotImplementedError
