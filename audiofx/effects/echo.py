import numpy as np

from audiofx.effects.base import Effect, Param, mix_param


class Echo(Effect):
    name = "Echo"
    params = [
        Param("delay_ms", "Czas opóźnienia [ms]", 1, 1000, 300, 1),
        Param("feedback", "Siła sprzężenia", 0.0, 0.9, 0.5, 0.01),
        mix_param(0.5),
    ]

    def _wet(self, x: np.ndarray) -> np.ndarray:
        raise NotImplementedError
