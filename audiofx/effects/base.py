from typing import NamedTuple

import numpy as np

from audiofx.dsp.mix import dry_wet


class Param(NamedTuple):
    name: str
    label: str
    min: float
    max: float
    default: float
    step: float


def mix_param(default: float = 1.0) -> Param:
    return Param("mix", "Mix", 0.0, 1.0, default, 0.01)


class Effect:
    name = "effect"
    params: list[Param] = [mix_param()]
    mix = 1.0

    def __init__(self, sample_rate: int, **values: float):
        self.sample_rate = sample_rate
        self.enabled = True
        for p in self.params:
            self.set_param(p.name, p.default)
        for name, value in values.items():
            self.set_param(name, value)

    def set_param(self, name: str, value: float) -> None:
        p = self._param(name)
        value = min(max(value, p.min), p.max)
        setattr(self, name, int(round(value)) if isinstance(p.step, int) else float(value))

    def _param(self, name: str) -> Param:
        for p in self.params:
            if p.name == name:
                return p
        raise KeyError(f"{self.name}: nieznany parametr '{name}'")

    def tail(self) -> int:
        return 0

    def process(self, signal: np.ndarray) -> np.ndarray:
        if signal.ndim == 1:
            x = np.concatenate((signal, np.zeros(self.tail())))
            return dry_wet(x, self._wet(x), self.mix)
        channels = [self.process(signal[:, c]) for c in range(signal.shape[1])]
        return np.stack(channels, axis=1)

    def _wet(self, x: np.ndarray) -> np.ndarray:
        raise NotImplementedError
