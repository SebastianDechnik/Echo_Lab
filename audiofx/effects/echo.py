import numpy as np

from audiofx.dsp.delay_line import delay
from audiofx.dsp.filters import decay_length, feedback_comb
from audiofx.effects.base import Effect, Param, mix_param


class Echo(Effect):
    name = "Echo"
    params = [
        Param("delay_ms", "Czas opóźnienia [ms]", 1, 1000, 300, 1),
        Param("feedback", "Siła sprzężenia", 0.0, 0.9, 0.5, 0.01),
        mix_param(0.5),
    ]

    def _samples(self) -> int:
        return round(self.delay_ms * self.sample_rate / 1000)

    def tail(self) -> int:
        return decay_length(self._samples(), self.feedback)

    def _wet(self, x: np.ndarray) -> np.ndarray:
        d = self._samples()
        return feedback_comb(delay(x, d), d, self.feedback)
