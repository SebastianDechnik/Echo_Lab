import threading

import numpy as np
import sounddevice as sd

FADE_S = 0.01


def _frames(signal: np.ndarray) -> np.ndarray:
    return np.asarray(signal, dtype=np.float32).reshape(len(signal), -1)


def _take(signal: np.ndarray, position: int, count: int, loop: bool) -> tuple[np.ndarray, int]:
    if loop:
        idx = (position + np.arange(count)) % len(signal)
        return signal[idx], (position + count) % len(signal)
    chunk = np.zeros((count, signal.shape[1]), dtype=np.float32)
    part = signal[position : position + count]
    chunk[: len(part)] = part
    return chunk, position + count


class Player:
    def __init__(self):
        self.stream = None
        self.signal = None
        self.sample_rate = 44100
        self.position = 0
        self.loop = False
        self.previous = None
        self.fade_left = 0
        self.lock = threading.Lock()

    def play(self, signal: np.ndarray, sample_rate: int, offset_s: float = 0.0, loop: bool = False) -> None:
        self.stop()
        self.signal = _frames(signal)
        self.sample_rate = sample_rate
        self.position = min(round(offset_s * sample_rate), len(self.signal))
        self.loop = loop
        self.previous = None
        self.fade_left = 0
        self.stream = sd.OutputStream(samplerate=sample_rate, channels=self.signal.shape[1], dtype="float32",
                                      callback=self._fill)
        self.stream.start()

    def swap(self, signal: np.ndarray) -> bool:
        frames = _frames(signal)
        with self.lock:
            if not self.active or frames.shape[1] != self.signal.shape[1]:
                return False
            self.previous = (self.signal, self.position)
            self.fade_left = round(FADE_S * self.sample_rate)
            self.signal = frames
            if self.loop:
                self.position %= len(frames)
        return True

    def _fill(self, outdata: np.ndarray, count: int, time, status) -> None:
        with self.lock:
            chunk, self.position = _take(self.signal, self.position, count, self.loop)
            if self.fade_left:
                old_signal, old_position = self.previous
                old, old_position = _take(old_signal, old_position, count, self.loop)
                n = min(self.fade_left, count)
                done = 1.0 - (self.fade_left - np.arange(n)) / round(FADE_S * self.sample_rate)
                chunk[:n] = old[:n] * (1.0 - done[:, None]) + chunk[:n] * done[:, None]
                self.previous = (old_signal, old_position)
                self.fade_left -= n
            outdata[:] = chunk
            if not self.loop and self.position >= len(self.signal):
                raise sd.CallbackStop

    @property
    def active(self) -> bool:
        return self.stream is not None and self.stream.active

    @property
    def seconds(self) -> float:
        heard = self.position / self.sample_rate - (self.stream.latency if self.stream is not None else 0.0)
        length = len(self.signal) / self.sample_rate
        return heard % length if self.loop else min(max(heard, 0.0), length)

    def stop(self) -> None:
        if self.stream is not None:
            self.stream.close()
            self.stream = None


class Recorder:
    def __init__(self, seconds: float, sample_rate: int = 44100, channels: int = 1):
        self.sample_rate = sample_rate
        self.channels = channels
        self.limit = round(seconds * sample_rate)
        self.chunks = []
        self.frames = 0
        self.level = 0.0
        self.stream = sd.InputStream(samplerate=sample_rate, channels=channels, dtype="float32",
                                     callback=self._receive)

    def _receive(self, data: np.ndarray, frames: int, time, status) -> None:
        n = min(frames, self.limit - self.frames)
        self.chunks.append(data[:n].copy())
        self.frames += n
        self.level = float(np.abs(data).max(initial=0.0))
        if self.frames >= self.limit:
            raise sd.CallbackStop

    @property
    def recording(self) -> bool:
        return self.stream.active and self.frames < self.limit

    @property
    def progress(self) -> float:
        return self.frames / self.limit

    @property
    def seconds(self) -> float:
        return self.frames / self.sample_rate

    @property
    def data(self) -> np.ndarray:
        chunks = list(self.chunks)
        data = np.concatenate(chunks).astype(float) if chunks else np.zeros((0, self.channels))
        return data[:, 0] if self.channels == 1 else data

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
