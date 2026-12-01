import numpy as np
import pytest

from audiofx.chain import EffectChain
from audiofx.dsp.delay_line import variable_delay
from audiofx.effects import (
    ALL_EFFECTS,
    Bitcrusher,
    Chorus,
    Delay,
    Distortion,
    Echo,
    Effect,
    Flanger,
    Phaser,
    Reverb,
    Tremolo,
)
from audiofx.effects.phaser import allpass_coeff
from tests.signals import impulse, noise, sine

FS = 44100


def test_base_params_contain_mix():
    assert [p.name for p in Effect.params] == ["mix"]


@pytest.mark.parametrize("cls", ALL_EFFECTS)
def test_defaults_from_params(cls):
    effect = cls(FS)
    for p in cls.params:
        assert p.min <= p.default <= p.max
        assert getattr(effect, p.name) == p.default


@pytest.mark.parametrize("cls", [c for c in ALL_EFFECTS if c is not Tremolo])
def test_every_effect_has_mix(cls):
    assert "mix" in [p.name for p in cls.params]


def test_tremolo_has_no_mix():
    assert [p.name for p in Tremolo.params] == ["rate_hz", "depth"]
    assert Tremolo(FS).mix == 1.0


def test_constructor_overrides_defaults():
    effect = Delay(FS, delay_ms=120, mix=0.2)
    assert effect.delay_ms == 120
    assert effect.mix == 0.2
    assert effect.gain == 0.7


def test_set_param_changes_one_value():
    effect = Phaser(FS)
    effect.set_param("rate_hz", 1.5)
    assert effect.rate_hz == 1.5
    assert effect.stages == 4


def test_set_param_integer_step_rounds():
    effect = Bitcrusher(FS)
    effect.set_param("bits", 5.7)
    assert effect.bits == 6
    assert isinstance(effect.bits, int)


def test_set_param_clamps_to_range():
    effect = Delay(FS)
    effect.set_param("gain", 3.0)
    effect.set_param("delay_ms", -5)
    assert effect.gain == 1.0
    assert effect.delay_ms == 1


def test_set_param_unknown_name():
    with pytest.raises(KeyError):
        Tremolo(FS).set_param("mix", 0.5)


def test_delay_impulse():
    y = Delay(FS, delay_ms=10, gain=0.6, mix=0.5).process(impulse(1000))
    d = 441
    assert len(y) == 1000 + d
    assert np.isclose(y[0], 0.5)
    assert np.isclose(y[d], 0.5 * 0.6)
    assert np.isclose(np.sum(np.abs(y)), 0.5 + 0.3)


def test_delay_full_mix_is_only_copy():
    y = Delay(FS, delay_ms=1, gain=1.0, mix=1.0).process(impulse(100))
    assert y[0] == 0.0
    assert y[44] == 1.0


def test_delay_stereo_keeps_channels():
    x = np.stack((impulse(500), 0.5 * impulse(500)), axis=1)
    y = Delay(FS, delay_ms=5).process(x)
    assert y.shape == (500 + 220, 2)
    assert np.allclose(y[:, 1], 0.5 * y[:, 0])


def test_echo_impulse_repeats_decay():
    d, g = 441, 0.5
    y = Echo(FS, delay_ms=10, feedback=g, mix=1.0).process(impulse(1000))
    peaks = np.arange(d, len(y), d)
    assert np.allclose(y[peaks], g ** np.arange(len(peaks)))
    assert np.isclose(np.sum(np.abs(y)), np.sum(g ** np.arange(len(peaks))))


def test_echo_tail_decays_below_floor():
    y = Echo(FS, delay_ms=10, feedback=0.9, mix=1.0).process(impulse(100))
    assert np.abs(y[-441:]).max() < 1e-3


def test_echo_without_feedback_is_single_copy():
    y = Echo(FS, delay_ms=10, feedback=0.0, mix=1.0).process(impulse(1000))
    assert y[441] == 1.0
    assert np.sum(np.abs(y)) == 1.0


def test_chain_normalizes_strong_echo():
    y = EffectChain([Echo(FS, delay_ms=5, feedback=0.9, mix=1.0)]).process(sine(441, 1.0))
    assert np.isclose(np.abs(y).max(), 0.99)


def test_chain_leaves_quiet_signal():
    x = 0.5 * noise(1000)
    assert np.allclose(EffectChain([Delay(FS, gain=0.0, mix=0.0)]).process(x)[:1000], x)


def test_reverb_tail_decays():
    y = Reverb(FS, room_size=0.2, mix=1.0).process(impulse(FS // 10))
    early = np.sum(y[: FS // 10] ** 2)
    late = np.sum(y[-FS // 10 :] ** 2)
    assert late < 1e-4 * early


def test_reverb_bigger_room_rings_longer():
    small = Reverb(FS, room_size=0.1, mix=1.0).process(impulse(FS // 10))
    big = Reverb(FS, room_size=0.9, mix=1.0).process(impulse(FS // 10))
    t = FS // 2
    assert len(big) > len(small)
    assert np.sum(big[t : t + FS // 10] ** 2) > 10 * np.sum(small[t : t + FS // 10] ** 2)


def test_reverb_dense_reflections():
    y = Reverb(FS, room_size=0.5, mix=1.0).process(impulse(FS // 10))
    window = y[FS // 10 : FS // 10 + 441]
    assert np.count_nonzero(np.abs(window) > 1e-6) > 0.5 * len(window)


def test_reverb_noise_stays_in_range_after_chain():
    y = EffectChain([Reverb(FS, room_size=1.0, mix=1.0)]).process(noise(FS))
    assert np.abs(y).max() <= 1.0
    assert np.all(np.isfinite(y))


def _power_at(y, center_s, freq, frame=4096, frames=4):
    start = int(center_s * FS) - frame * frames // 2
    window = np.hanning(frame)
    spectra = [np.abs(np.fft.rfft(window * y[start + k * frame : start + (k + 1) * frame])) ** 2 for k in range(frames)]
    return np.mean(spectra, axis=0)[round(freq * frame / FS)]


def test_flanger_without_depth_is_fixed_1ms_delay():
    x = noise(2000)
    y = Flanger(FS, depth=0.0, mix=1.0).process(x)
    assert np.allclose(y, variable_delay(np.concatenate((x, np.zeros(45))), np.full(2045, 44.1)))


def test_flanger_delay_stays_in_range():
    y = Flanger(FS, depth=1.0, rate_hz=5.0, mix=1.0).process(impulse(FS))
    nonzero = np.flatnonzero(np.abs(y) > 1e-12)
    assert nonzero.min() >= round(0.001 * FS) - 1
    assert nonzero.max() <= round(0.010 * FS) + 1


def test_flanger_notches_move():
    y = Flanger(FS, depth=1.0, rate_hz=0.1, mix=0.5).process(noise(10 * FS))
    assert _power_at(y, 7.5, 500) < 0.05 * _power_at(y, 7.5, 1000)
    assert _power_at(y, 2.5, 550) < 0.1 * _power_at(y, 2.5, 500)


def test_allpass_coeff_gives_quarter_phase_at_break_frequency():
    a = allpass_coeff(np.array(1000.0), FS)
    w = 2 * np.pi * 1000 / FS
    z = np.exp(-1j * w)
    assert np.isclose(np.angle((a + z) / (1 + a * z)), -np.pi / 2)


def test_phaser_full_wet_keeps_energy():
    x = noise(FS)
    y = Phaser(FS, stages=8, rate_hz=1.0, mix=1.0).process(x)
    assert len(y) == len(x)
    assert np.isclose(np.sum(y**2), np.sum(x**2), rtol=0.05)


def test_phaser_notch_follows_lfo():
    y = Phaser(FS, stages=2, rate_hz=0.05, mix=0.5).process(noise(20 * FS))
    at_max = _power_at(y, 5.0, 2000)
    at_min = _power_at(y, 15.0, 2000)
    assert at_max < 0.05 * at_min
    assert _power_at(y, 15.0, 200) < 0.05 * _power_at(y, 5.0, 200)


def test_tremolo_envelope_on_sine():
    x = sine(1000, 1.0)
    y = Tremolo(FS, rate_hz=4.0, depth=0.6).process(x)
    loud = np.abs(x) > 0.5
    ratio = y[loud] / x[loud]
    assert np.isclose(ratio.min(), 0.4, atol=1e-3)
    assert np.isclose(ratio.max(), 1.0, atol=1e-3)


def test_tremolo_envelope_period():
    y = Tremolo(FS, rate_hz=5.0, depth=1.0).process(np.ones(FS))
    period = FS // 5
    assert np.allclose(y[:-period], y[period:])
    assert np.isclose(y.min(), 0.0, atol=1e-6)


def test_distortion_keeps_range_and_unity_peak():
    x = np.linspace(-1.0, 1.0, 1001)
    y = Distortion(FS, drive=20.0, mix=1.0).process(x)
    assert np.abs(y).max() <= 1.0
    assert np.isclose(y[-1], 1.0)
    assert np.isclose(y[0], -1.0)
    assert np.all(np.diff(y) >= 0)


def test_distortion_low_drive_is_almost_linear():
    x = 0.1 * sine(440, 0.1)
    y = Distortion(FS, drive=1.0, mix=1.0).process(x)
    assert np.allclose(y, x / np.tanh(1.0), atol=1e-3)


def test_chorus_delay_stays_in_range():
    y = Chorus(FS, depth=1.0, rate_hz=3.0, mix=1.0).process(impulse(FS))
    nonzero = np.flatnonzero(np.abs(y) > 1e-12)
    assert nonzero.min() >= round(0.020 * FS) - 1
    assert nonzero.max() <= round(0.030 * FS) + 1
    assert len(y) == FS + round(0.030 * FS)


def test_bitcrusher_one_bit_has_three_levels():
    y = Bitcrusher(FS, bits=1, downsample=1, mix=1.0).process(noise(1000))
    assert set(np.unique(y)) <= {-1.0, 0.0, 1.0}


def test_bitcrusher_holds_blocks():
    y = Bitcrusher(FS, bits=16, downsample=4, mix=1.0).process(noise(1000))
    blocks = y.reshape(-1, 4)
    assert np.all(blocks == blocks[:, :1])
    assert not np.all(blocks[1:, 0] == blocks[:-1, 0])
