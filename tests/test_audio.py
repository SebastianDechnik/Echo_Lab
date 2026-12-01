import numpy as np
import pytest
import sounddevice as sd
import soundfile as sf

from audiofx.audio import device
from audiofx.audio.files import load_wav, save_wav
from tests.signals import noise

FS = 44100


def test_save_and_load_roundtrip(tmp_path):
    path = str(tmp_path / "x.wav")
    x = 0.5 * noise(1000)
    save_wav(path, x, FS)
    y, fs = load_wav(path)
    assert fs == FS
    assert np.allclose(y, x, atol=1e-4)


def test_save_clips_to_range(tmp_path):
    path = str(tmp_path / "x.wav")
    save_wav(path, np.array([2.0, -2.0, 0.5]), FS)
    y, _ = load_wav(path)
    assert np.abs(y).max() <= 1.0


def test_load_stereo_keeps_channels(tmp_path):
    path = str(tmp_path / "x.wav")
    save_wav(path, np.stack((noise(500), noise(500, seed=1)), axis=1) * 0.5, FS)
    y, _ = load_wav(path)
    assert y.shape == (500, 2)


def test_load_text_file_gives_readable_error(tmp_path):
    path = tmp_path / "notatki.wav"
    path.write_text("to nie jest dźwięk")
    with pytest.raises(ValueError, match="notatki.wav"):
        load_wav(str(path))


def test_load_other_audio_format_is_rejected(tmp_path):
    path = str(tmp_path / "x.flac")
    sf.write(path, 0.5 * noise(500), FS)
    with pytest.raises(ValueError, match="FLAC"):
        load_wav(path)


def test_load_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_wav(str(tmp_path / "brak.wav"))


class FakeStream:
    def __init__(self, samplerate, channels, dtype, callback):
        self.callback = callback
        self.active = False
        self.closed = False

    def start(self):
        self.active = True

    def close(self):
        self.active = False
        self.closed = True

    def feed(self, data):
        try:
            self.callback(data, len(data), None, None)
        except sd.CallbackStop:
            self.active = False


@pytest.fixture
def fake_input(monkeypatch):
    monkeypatch.setattr(device.sd, "InputStream", FakeStream)


def test_recorder_collects_until_full(fake_input):
    recorder = device.Recorder(0.01, FS)
    recorder.start()
    chunks = [0.25 * noise(100, seed=k)[:, None] for k in range(5)]
    for chunk in chunks:
        recorder.stream.feed(chunk)
    assert not recorder.recording
    assert recorder.progress == 1.0
    y = recorder.stop()
    assert y.shape == (441,)
    assert np.array_equal(y, np.concatenate(chunks)[:441, 0])
    assert recorder.stream.closed


def test_recorder_stopped_early_returns_partial(fake_input):
    recorder = device.Recorder(1.0, FS)
    recorder.start()
    recorder.stream.feed(np.full((300, 1), 0.5))
    assert recorder.recording
    assert np.isclose(recorder.seconds, 300 / FS)
    assert recorder.level == 0.5
    assert len(recorder.stop()) == 300


def test_recorder_stereo_keeps_channels(fake_input):
    recorder = device.Recorder(0.01, FS, channels=2)
    recorder.start()
    recorder.stream.feed(np.full((441, 2), 0.1))
    assert recorder.stop().shape == (441, 2)
