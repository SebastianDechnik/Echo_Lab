import numpy as np

from audiofx.effects.base import Effect, Param, mix_param


class Distortion(Effect):
    name = "Przester"
    params = [
        Param("drive", "Stopień przesterowania", 1.0, 50.0, 10.0, 0.5),
        mix_param(1.0),
    ]

    def _wet(self, x: np.ndarray) -> np.ndarray:
        return np.tanh(self.drive * x) / np.tanh(self.drive)
