import numpy as np

from audiofx.dsp.delay_line import variable_delay
from audiofx.dsp.lfo import lfo
from audiofx.effects.base import Effect, Param, mix_param

MIN_DELAY_MS = 1.0
SWEEP_MS = 9.0


class Flanger(Effect):
    name = "Flanger"
    params = [
        Param("depth", "Głębokość", 0.0, 1.0, 0.5, 0.01),
        Param("rate_hz", "Szybkość LFO [Hz]", 0.05, 5.0, 0.25, 0.05),
        mix_param(0.5),
    ]

    def _max_delay_ms(self) -> float:
        return MIN_DELAY_MS + self.depth * SWEEP_MS

    def tail(self) -> int:
        return int(np.ceil(self._max_delay_ms() * self.sample_rate / 1000))

    def _wet(self, x: np.ndarray) -> np.ndarray:
        delay_ms = MIN_DELAY_MS + self.depth * SWEEP_MS * lfo(len(x), self.rate_hz, self.sample_rate)
        return variable_delay(x, delay_ms * self.sample_rate / 1000)
