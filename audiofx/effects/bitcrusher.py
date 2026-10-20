import numpy as np

from audiofx.effects.base import Effect


class Bitcrusher(Effect):
    name = "Bitcrusher"

    def __init__(self, sample_rate: int, bits: int = 8, downsample: int = 1, mix: float = 1.0):
        super().__init__(sample_rate, mix)
        self.bits = bits
        self.downsample = downsample

    def _wet(self, x: np.ndarray) -> np.ndarray:
        raise NotImplementedError
