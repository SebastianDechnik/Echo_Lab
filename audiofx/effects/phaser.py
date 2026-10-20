import numpy as np

from audiofx.dsp.filters import first_order_allpass
from audiofx.dsp.lfo import lfo
from audiofx.effects.base import Effect, Param, mix_param

MIN_FREQ_HZ = 200.0
MAX_FREQ_HZ = 2000.0


def allpass_coeff(freq_hz: np.ndarray, sample_rate: int) -> np.ndarray:
    t = np.tan(np.pi * freq_hz / sample_rate)
    return (t - 1.0) / (t + 1.0)


class Phaser(Effect):
    name = "Phaser"
    params = [
        Param("stages", "Liczba filtrów", 2, 8, 4, 1),
        Param("rate_hz", "Szybkość LFO [Hz]", 0.05, 5.0, 0.5, 0.05),
        mix_param(0.5),
    ]

    def _wet(self, x: np.ndarray) -> np.ndarray:
        sweep = lfo(len(x), self.rate_hz, self.sample_rate)
        freq = MIN_FREQ_HZ * (MAX_FREQ_HZ / MIN_FREQ_HZ) ** sweep
        coeffs = allpass_coeff(freq, self.sample_rate)
        y = x
        for _ in range(self.stages):
            y = first_order_allpass(y, coeffs)
        return y
