import numpy as np

from audiofx.effects.base import Effect, Param, mix_param


class Delay(Effect):
    name = "Opóźnienie"
    params = [
        Param("delay_ms", "Czas opóźnienia [ms]", 1, 1000, 300, 1),
        Param("gain", "Głośność kopii", 0.0, 1.0, 0.7, 0.01),
        mix_param(0.5),
    ]

    def _wet(self, x: np.ndarray) -> np.ndarray:
        raise NotImplementedError
