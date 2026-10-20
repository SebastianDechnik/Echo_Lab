import numpy as np

from audiofx.effects.base import Effect, Param, mix_param


class Phaser(Effect):
    name = "Phaser"
    params = [
        Param("stages", "Liczba filtrów", 2, 8, 4, 1),
        Param("rate_hz", "Szybkość LFO [Hz]", 0.05, 5.0, 0.5, 0.05),
        mix_param(0.5),
    ]

    def _wet(self, x: np.ndarray) -> np.ndarray:
        raise NotImplementedError
