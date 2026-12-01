from audiofx.chain import EffectChain
from audiofx.effects import ALL_EFFECTS

EFFECTS_BY_CLASS = {cls.__name__: cls for cls in ALL_EFFECTS}

PRESETS: dict[str, list[tuple[str, dict]]] = {
    "Hala": [
        ("Delay", {"delay_ms": 80, "gain": 0.4, "mix": 0.3}),
        ("Reverb", {"room_size": 0.85, "mix": 0.45}),
    ],
    "Gitara rockowa": [
        ("Distortion", {"drive": 15.0, "mix": 1.0}),
        ("Chorus", {"depth": 0.3, "rate_hz": 0.8, "mix": 0.3}),
        ("Reverb", {"room_size": 0.3, "mix": 0.2}),
    ],
    "Retro konsola": [
        ("Bitcrusher", {"bits": 4, "downsample": 8, "mix": 1.0}),
        ("Tremolo", {"rate_hz": 6.0, "depth": 0.2}),
    ],
    "Kosmos": [
        ("Flanger", {"depth": 0.8, "rate_hz": 0.15, "mix": 0.5}),
        ("Echo", {"delay_ms": 450, "feedback": 0.6, "mix": 0.4}),
        ("Reverb", {"room_size": 1.0, "mix": 0.5}),
    ],
}


def build_chain(preset_name: str, sample_rate: int) -> EffectChain:
    return EffectChain([EFFECTS_BY_CLASS[name](sample_rate, **values) for name, values in PRESETS[preset_name]])
