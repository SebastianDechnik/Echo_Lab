import numpy as np

from audiofx.dsp.lfo import lfo
from audiofx.effects.base import Effect, Param


class Tremolo(Effect):
    name = "Tremolo"
    params = [
        Param("rate_hz", "Szybkość LFO [Hz]", 1.0, 10.0, 5.0, 0.1),
        Param("depth", "Głębokość", 0.0, 1.0, 0.5, 0.01),
    ]

    def _wet(self, x: np.ndarray) -> np.ndarray:
        return x * (1.0 - self.depth + self.depth * lfo(len(x), self.rate_hz, self.sample_rate))
