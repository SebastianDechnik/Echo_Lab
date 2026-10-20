import numpy as np


def dry_wet(dry: np.ndarray, wet: np.ndarray, mix: float) -> np.ndarray:
    return (1.0 - mix) * dry + mix * wet
