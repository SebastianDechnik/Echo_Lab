import numpy as np


class DelayLine:
    def __init__(self, max_delay: int):
        self.buffer = np.zeros(max_delay + 1)
        self.pos = 0

    def write(self, sample: float) -> None:
        raise NotImplementedError

    def read(self, delay: float) -> float:
        raise NotImplementedError
