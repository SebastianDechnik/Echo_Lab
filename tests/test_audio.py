import numpy as np
import pytest
import sounddevice as sd
import soundfile as sf

from audiofx.audio import device
from audiofx.audio.files import load_audio, save_audio
from tests.signals import noise

FS = 44100


def test_save_and_load_roundtrip(tmp_path):
    path = str(tmp_path / "x.wav")
    x = 0.5 * noise(1000)
    save_audio(path, x, FS)
    y, fs = load_audio(path)
    assert fs == FS
    assert np.allclose(y, x, atol=1e-4)


def test_save_clips_to_range(tmp_path):
    path = str(tmp_path / "x.wav")
    save_audio(path, np.array([2.0, -2.0, 0.5]), FS)
    y, _ = load_audio(path)
    assert np.abs(y).max() <= 1.0


def test_load_stereo_keeps_channels(tmp_path):
    path = str(tmp_path / "x.wav")
    save_audio(path, np.stack((noise(500), noise(500, seed=1)), axis=1) * 0.5, FS)
    y, _ = load_audio(path)
    assert y.shape == (500, 2)


def test_save_flac_is_lossless(tmp_path):
    path = str(tmp_path / "x.flac")
    x = 0.5 * noise(1000)
    save_audio(path, x, FS)
    y, fs = sf.read(path)
    assert sf.info(path).format == "FLAC"
    assert fs == FS
    assert np.allclose(y, x, atol=1e-6)


def test_save_mp3_keeps_sound(tmp_path):
    path = str(tmp_path / "x.mp3")
    t = np.arange(FS) / FS
    x = 0.5 * np.sin(2 * np.pi * 440 * t)
    save_audio(path, x, FS)
    y, fs = sf.read(path)
    assert sf.info(path).format == "MP3"
    assert fs == FS
    assert abs(len(y) - len(x)) < 0.1 * FS
    assert np.isclose(np.sqrt(np.mean(y**2)), np.sqrt(np.mean(x**2)), rtol=0.1)


def test_save_mp3_rejects_unsupported_rate(tmp_path):
    with pytest.raises(ValueError, match="96000"):
        save_audio(str(tmp_path / "x.mp3"), noise(1000), 96000)


def test_save_unknown_extension_is_rejected(tmp_path):
    with pytest.raises(ValueError, match=".ogg"):
        save_audio(str(tmp_path / "x.ogg"), noise(1000), FS)


def test_load_text_file_gives_readable_error(tmp_path):
    path = tmp_path / "notatki.wav"
    path.write_text("to nie jest dźwięk")
    with pytest.raises(ValueError, match="notatki.wav"):
        load_audio(str(path))


def test_load_flac(tmp_path):
    path = str(tmp_path / "x.flac")
    x = 0.5 * noise(500)
    save_audio(path, x, FS)
    y, fs = load_audio(path)
    assert fs == FS
    assert np.allclose(y, x, atol=1e-6)


def test_load_mp3(tmp_path):
    path = str(tmp_path / "x.mp3")
    save_audio(path, 0.5 * np.sin(2 * np.pi * 440 * np.arange(FS) / FS), FS)
    y, fs = load_audio(path)
    assert fs == FS
    assert y.ndim == 1
    assert abs(len(y) - FS) < 0.1 * FS


def test_load_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_audio(str(tmp_path / "brak.wav"))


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


def test_recorder_empty_before_input(fake_input):
    recorder = device.Recorder(1.0, FS)
    recorder.start()
    assert recorder.data.shape == (0,)
    assert recorder.stop().shape == (0,)


class FakeOutput:
    def __init__(self, samplerate, channels, dtype, callback):
        self.callback = callback
        self.channels = channels
        self.active = False
        self.latency = 0.0

    def start(self):
        self.active = True

    def close(self):
        self.active = False

    def pull(self, count):
        out = np.zeros((count, self.channels), dtype=np.float32)
        try:
            self.callback(out, count, None, None)
        except sd.CallbackStop:
            self.active = False
        return out


@pytest.fixture
def fake_output(monkeypatch):
    monkeypatch.setattr(device.sd, "OutputStream", FakeOutput)


def test_player_plays_from_offset_and_stops_at_end(fake_output):
    player = device.Player()
    x = np.arange(100, dtype=float) / 100
    player.play(x, 100, offset_s=0.5)
    out = player.stream.pull(30)
    assert np.allclose(out[:, 0], x[50:80])
    assert player.active
    out = player.stream.pull(30)
    assert np.allclose(out[:20, 0], x[80:]) and np.all(out[20:] == 0)
    assert not player.active


def test_player_loops(fake_output):
    player = device.Player()
    x = np.arange(10, dtype=float) / 10
    player.play(x, 100, loop=True)
    out = player.stream.pull(25)
    assert np.allclose(out[:, 0], np.tile(x, 3)[:25])
    assert player.active
    assert np.isclose(player.seconds, 0.05)


def test_player_swap_crossfades_without_restart(fake_output):
    player = device.Player()
    fs = 1000
    player.play(np.ones(fs), fs)
    stream = player.stream
    stream.pull(100)
    assert player.swap(-np.ones(fs))
    out = stream.pull(30)[:, 0]
    assert player.stream is stream
    fade = round(device.FADE_S * fs)
    assert np.all(np.diff(out[:fade]) < 0)
    assert out[0] > 0.5 and np.allclose(out[fade:], -1.0)
    assert player.position == 130


def test_player_swap_rejects_other_channel_count(fake_output):
    player = device.Player()
    player.play(np.ones(100), 100)
    assert not player.swap(np.ones((100, 2)))
