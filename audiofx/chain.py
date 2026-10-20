import numpy as np

from audiofx.effects.base import Effect


class EffectChain:
    def __init__(self, effects: list[Effect] | None = None):
        self.effects = effects or []

    def add(self, effect: Effect) -> None:
        self.effects.append(effect)

    def remove(self, index: int) -> None:
        del self.effects[index]

    def process(self, signal: np.ndarray) -> np.ndarray:
        for effect in self.effects:
            signal = effect.process(signal)
        return signal
