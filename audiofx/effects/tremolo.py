import numpy as np

from audiofx.effects.base import Effect, Param


class Tremolo(Effect):
    name = "Tremolo"
    params = [
        Param("rate_hz", "Szybkość LFO [Hz]", 1.0, 10.0, 5.0, 0.1),
        Param("depth", "Głębokość", 0.0, 1.0, 0.5, 0.01),
    ]

    def _wet(self, x: np.ndarray) -> np.ndarray:
        raise NotImplementedError
