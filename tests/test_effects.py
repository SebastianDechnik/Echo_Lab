import pytest

from audiofx.effects import ALL_EFFECTS, Bitcrusher, Delay, Effect, Phaser, Tremolo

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
