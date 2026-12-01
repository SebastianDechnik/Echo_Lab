import os

import numpy as np
import soundfile as sf


def load_wav(path: str) -> tuple[np.ndarray, int]:
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Nie znaleziono pliku „{path}”.")
    try:
        info = sf.info(path)
    except sf.SoundFileError as error:
        raise ValueError(f"Plik „{os.path.basename(path)}” nie jest plikiem WAV.") from error
    if info.format != "WAV":
        raise ValueError(f"Plik „{os.path.basename(path)}” nie jest plikiem WAV (format: {info.format}).")
    data, sample_rate = sf.read(path, dtype="float64")
    return data, sample_rate


def save_wav(path: str, signal: np.ndarray, sample_rate: int) -> None:
    sf.write(path, np.clip(signal, -1.0, 1.0), sample_rate)
