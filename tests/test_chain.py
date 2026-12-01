import numpy as np
import pytest

from audiofx.chain import EffectChain
from audiofx.effects import Delay, Distortion, Echo, Tremolo
from audiofx.presets import PRESETS, build_chain
from tests.signals import noise

FS = 44100


def test_move_changes_order():
    a, b, c = Delay(FS), Echo(FS), Tremolo(FS)
    chain = EffectChain([a, b, c])
    chain.move(0, 2)
    assert chain.effects == [b, c, a]
    chain.move(2, 0)
    assert chain.effects == [a, b, c]
    chain.move(1, 0)
    assert chain.effects == [b, a, c]


def test_order_changes_result():
    x = 0.8 * noise(2000)
    gain_then_clip = EffectChain([Tremolo(FS, depth=0.5), Distortion(FS, drive=30.0)])
    clip_then_gain = EffectChain([Distortion(FS, drive=30.0), Tremolo(FS, depth=0.5)])
    assert not np.allclose(gain_then_clip.process(x), clip_then_gain.process(x))


def test_remove():
    chain = EffectChain([Delay(FS), Echo(FS)])
    chain.remove(0)
    assert [type(e) for e in chain.effects] == [Echo]


def test_empty_chain_returns_input():
    x = 0.5 * noise(100)
    assert np.array_equal(EffectChain().process(x), x)


@pytest.mark.parametrize("name", list(PRESETS))
def test_preset_processes_noise(name):
    chain = build_chain(name, FS)
    assert len(chain.effects) == len(PRESETS[name])
    y = chain.process(0.5 * noise(FS // 2))
    assert len(y) >= FS // 2
    assert np.all(np.isfinite(y))
    assert np.abs(y).max() <= 1.0


def test_preset_values_are_applied():
    chain = build_chain("Retro konsola", FS)
    assert chain.effects[0].bits == 4
    assert chain.effects[0].downsample == 8


def test_unknown_preset():
    with pytest.raises(KeyError):
        build_chain("Nie ma takiego", FS)
