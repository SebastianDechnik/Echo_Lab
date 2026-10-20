import numpy as np
import soundfile as sf


def load_wav(path: str) -> tuple[np.ndarray, int]:
    data, sample_rate = sf.read(path, dtype="float64")
    return data, sample_rate


def save_wav(path: str, signal: np.ndarray, sample_rate: int) -> None:
    sf.write(path, np.clip(signal, -1.0, 1.0), sample_rate)
