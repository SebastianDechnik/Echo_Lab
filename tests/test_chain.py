import numpy as np
import pytest

from audiofx.chain import EffectChain
from audiofx.effects import Delay, Distortion, Echo, Tremolo
from audiofx.presets import (
    PRESETS,
    build_chain,
    chain_from_entries,
    chain_to_entries,
    load_user_presets,
    save_user_presets,
)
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
    chain = build_chain("Muzyka z gier retro", FS)
    assert chain.effects[0].bits == 4
    assert chain.effects[0].downsample == 8


def test_unknown_preset():
    with pytest.raises(KeyError):
        build_chain("Nie ma takiego", FS)


def test_disabled_effect_is_skipped():
    x = 0.5 * noise(1000)
    tremolo = Tremolo(FS, depth=1.0)
    tremolo.enabled = False
    assert np.array_equal(EffectChain([tremolo]).process(x), x)
    echo = Echo(FS, delay_ms=5, mix=1.0)
    echo.enabled = False
    y = EffectChain([echo, Distortion(FS, drive=5.0)]).process(x)
    assert np.allclose(y, Distortion(FS, drive=5.0).process(x))


def test_chain_entries_roundtrip_keeps_params_and_bypass():
    chain = build_chain("Gitara metalowa", FS)
    chain.effects[1].set_param("feedback", 0.25)
    chain.effects[2].enabled = False
    copy = chain_from_entries(chain_to_entries(chain), FS)
    assert [type(e) for e in copy.effects] == [type(e) for e in chain.effects]
    assert copy.effects[1].feedback == 0.25
    assert [e.enabled for e in copy.effects] == [True, True, False]


def test_user_presets_file_roundtrip(tmp_path):
    path = str(tmp_path / "presety.json")
    chain = build_chain("Muzyka z gier retro", FS)
    chain.effects[0].enabled = False
    save_user_presets(path, {"Mój ąę": chain_to_entries(chain)})
    loaded = load_user_presets(path)
    assert list(loaded) == ["Mój ąę"]
    rebuilt = build_chain("Mój ąę", FS, loaded)
    assert rebuilt.effects[0].bits == 4 and not rebuilt.effects[0].enabled
    assert isinstance(rebuilt.effects[0].bits, int)


def test_user_presets_missing_file_is_empty(tmp_path):
    assert load_user_presets(str(tmp_path / "brak.json")) == {}


@pytest.mark.parametrize("content", ["{zepsuty", '{"A": [{"effect": "Nieznany", "params": {}}]}', '[1, 2]'])
def test_user_presets_bad_file_gives_readable_error(tmp_path, content):
    path = tmp_path / "presety.json"
    path.write_text(content)
    with pytest.raises(ValueError, match="presety.json|Nieznany"):
        load_user_presets(str(path))
