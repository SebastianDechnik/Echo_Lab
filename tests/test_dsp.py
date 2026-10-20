import numpy as np

from audiofx.dsp.delay_line import delay, variable_delay
from audiofx.dsp.filters import decay_length, feedback_comb, first_order_allpass, schroeder_allpass
from audiofx.dsp.lfo import lfo
from tests.signals import impulse, noise

FS = 44100


def test_delay_moves_impulse():
    y = delay(impulse(100), 10)
    assert y[10] == 1.0
    assert np.sum(np.abs(y)) == 1.0
    assert len(y) == 100


def test_delay_longer_than_signal():
    assert np.all(delay(impulse(10), 20) == 0.0)


def test_variable_delay_integer_matches_delay():
    x = noise(1000)
    assert np.allclose(variable_delay(x, np.full(1000, 7.0)), delay(x, 7))


def test_variable_delay_fractional_splits_impulse():
    y = variable_delay(impulse(10), np.full(10, 2.5))
    assert np.allclose(y, [0, 0, 0.5, 0.5, 0, 0, 0, 0, 0, 0])


def test_lfo_range_and_period():
    rate = 5.0
    y = lfo(FS, rate, FS)
    period = int(FS / rate)
    assert abs(y.min()) < 1e-6
    assert abs(y.max() - 1.0) < 1e-6
    assert np.allclose(y[:period], y[period : 2 * period])


def test_lfo_phase():
    assert np.isclose(lfo(1, 1.0, FS, phase=np.pi / 2)[0], 1.0)


def test_feedback_comb_impulse_response():
    d, g = 100, 0.6
    y = feedback_comb(impulse(1000), d, g)
    peaks = np.arange(0, 1000, d)
    assert np.allclose(y[peaks], g ** np.arange(len(peaks)))
    mask = np.ones(1000, bool)
    mask[peaks] = False
    assert np.all(y[mask] == 0.0)


def test_feedback_comb_does_not_modify_input():
    x = impulse(500)
    feedback_comb(x, 50, 0.5)
    assert np.sum(x) == 1.0


def test_schroeder_allpass_energy():
    y = schroeder_allpass(impulse(20000), 100, 0.7)
    assert np.isclose(np.sum(y**2), 1.0, atol=1e-6)


def test_first_order_allpass_flat_magnitude():
    for a in (-0.7, 0.0, 0.5, 0.9):
        h = first_order_allpass(impulse(4096), np.full(4096, a))
        assert np.allclose(np.abs(np.fft.rfft(h)), 1.0, atol=1e-6)


def test_first_order_allpass_scalar_coeff():
    x = noise(200)
    assert np.allclose(first_order_allpass(x, np.array(0.3)), first_order_allpass(x, np.full(200, 0.3)))


def test_decay_length_reaches_floor():
    d, g = 100, 0.5
    n = decay_length(d, g)
    assert n % d == 0
    assert g ** (n // d - 1) < 1e-3
    assert decay_length(d, 0.0) == d
