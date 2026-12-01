import numpy as np
import sounddevice as sd


def play(signal: np.ndarray, sample_rate: int) -> None:
    sd.stop()
    sd.play(signal, sample_rate)


def stop() -> None:
    sd.stop()


class Recorder:
    def __init__(self, seconds: float, sample_rate: int = 44100, channels: int = 1):
        self.sample_rate = sample_rate
        self.buffer = np.zeros((round(seconds * sample_rate), channels))
        self.frames = 0
        self.level = 0.0
        self.stream = sd.InputStream(samplerate=sample_rate, channels=channels, dtype="float32",
                                     callback=self._receive)

    def _receive(self, data: np.ndarray, frames: int, time, status) -> None:
        n = min(frames, len(self.buffer) - self.frames)
        self.buffer[self.frames : self.frames + n] = data[:n]
        self.frames += n
        self.level = float(np.abs(data).max(initial=0.0))
        if self.frames >= len(self.buffer):
            raise sd.CallbackStop

    @property
    def recording(self) -> bool:
        return self.stream.active and self.frames < len(self.buffer)

    @property
    def progress(self) -> float:
        return self.frames / len(self.buffer)

    @property
    def seconds(self) -> float:
        return self.frames / self.sample_rate

    @property
    def data(self) -> np.ndarray:
        data = self.buffer[: self.frames]
        return data[:, 0] if data.shape[1] == 1 else data

    def start(self) -> None:
        self.stream.start()

    def stop(self) -> np.ndarray:
        self.stream.close()
        return self.data


def record(seconds: float, sample_rate: int = 44100, channels: int = 1) -> np.ndarray:
    recorder = Recorder(seconds, sample_rate, channels)
    recorder.start()
    while recorder.recording:
        sd.sleep(20)
    return recorder.stop()
