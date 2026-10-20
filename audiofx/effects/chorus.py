import numpy as np

from audiofx.effects.base import Effect, Param, mix_param


class Chorus(Effect):
    name = "Chorus"
    params = [
        Param("depth", "Głębokość", 0.0, 1.0, 0.5, 0.01),
        Param("rate_hz", "Szybkość LFO [Hz]", 0.1, 3.0, 1.0, 0.05),
        mix_param(0.5),
    ]

    def _wet(self, x: np.ndarray) -> np.ndarray:
        raise NotImplementedError
