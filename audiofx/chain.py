import numpy as np

from audiofx.effects.base import Effect

PEAK = 0.99


class EffectChain:
    def __init__(self, effects: list[Effect] | None = None):
        self.effects = effects or []

    def add(self, effect: Effect) -> None:
        self.effects.append(effect)

    def remove(self, index: int) -> None:
        del self.effects[index]

    def move(self, source: int, target: int) -> None:
        self.effects.insert(target, self.effects.pop(source))

    def process(self, signal: np.ndarray) -> np.ndarray:
        for effect in self.effects:
            if effect.enabled:
                signal = effect.process(signal)
        peak = np.max(np.abs(signal), initial=0.0)
        return signal * (PEAK / peak) if peak > 1.0 else signal
