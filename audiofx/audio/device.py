import numpy as np
import sounddevice as sd


def play(signal: np.ndarray, sample_rate: int) -> None:
    sd.stop()
    sd.play(signal, sample_rate)


def stop() -> None:
    sd.stop()


def record(seconds: float, sample_rate: int = 44100, channels: int = 1) -> np.ndarray:
    raise NotImplementedError
