import numpy as np

from audiofx.dsp.delay_line import delay
from audiofx.effects.base import Effect, Param, mix_param


class Delay(Effect):
    name = "Opóźnienie"
    params = [
        Param("delay_ms", "Czas opóźnienia [ms]", 1, 1000, 300, 1),
        Param("gain", "Głośność kopii", 0.0, 1.0, 0.7, 0.01),
        mix_param(0.5),
    ]

    def _samples(self) -> int:
        return round(self.delay_ms * self.sample_rate / 1000)

    def tail(self) -> int:
        return self._samples()

    def _wet(self, x: np.ndarray) -> np.ndarray:
        return self.gain * delay(x, self._samples())
