import numpy as np

from audiofx.effects.base import Effect, Param, mix_param


class Flanger(Effect):
    name = "Flanger"
    params = [
        Param("depth", "Głębokość", 0.0, 1.0, 0.5, 0.01),
        Param("rate_hz", "Szybkość LFO [Hz]", 0.05, 5.0, 0.25, 0.05),
        mix_param(0.5),
    ]

    def _wet(self, x: np.ndarray) -> np.ndarray:
        raise NotImplementedError
