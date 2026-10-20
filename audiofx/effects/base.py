import numpy as np

from audiofx.dsp.mix import dry_wet


class Effect:
    name = "effect"

    def __init__(self, sample_rate: int, mix: float = 1.0):
        self.sample_rate = sample_rate
        self.mix = mix

    def process(self, signal: np.ndarray) -> np.ndarray:
        if signal.ndim == 1:
            return dry_wet(signal, self._wet(signal), self.mix)
        channels = [self.process(signal[:, c]) for c in range(signal.shape[1])]
        return np.stack(channels, axis=1)

    def _wet(self, x: np.ndarray) -> np.ndarray:
        raise NotImplementedError
