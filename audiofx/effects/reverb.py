import numpy as np

from audiofx.dsp.filters import feedback_comb, schroeder_allpass
from audiofx.effects.base import Effect, Param, mix_param

COMB_DELAYS_MS = (29.7, 37.1, 41.1, 43.7)
ALLPASS_DELAYS_MS = (5.0, 1.7)
ALLPASS_GAIN = 0.7
MIN_DECAY_S = 0.3
MAX_DECAY_S = 4.0


class Reverb(Effect):
    name = "Pogłos"
    params = [
        Param("room_size", "Wielkość pomieszczenia", 0.0, 1.0, 0.5, 0.01),
        mix_param(0.3),
    ]

    def _decay_s(self) -> float:
        return MIN_DECAY_S + self.room_size * (MAX_DECAY_S - MIN_DECAY_S)

    def _samples(self, ms: float) -> int:
        return round(ms * self.sample_rate / 1000)

    def tail(self) -> int:
        return round(self._decay_s() * self.sample_rate)

    def _wet(self, x: np.ndarray) -> np.ndarray:
        decay = self._decay_s()
        y = np.zeros_like(x)
        for ms in COMB_DELAYS_MS:
            gain = 10 ** (-3 * ms / 1000 / decay)
            y += feedback_comb(x, self._samples(ms), gain)
        y /= len(COMB_DELAYS_MS)
        for ms in ALLPASS_DELAYS_MS:
            y = schroeder_allpass(y, self._samples(ms), ALLPASS_GAIN)
        return y
