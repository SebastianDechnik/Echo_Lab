import json
import os

from audiofx.chain import EffectChain
from audiofx.effects import ALL_EFFECTS

EFFECTS_BY_CLASS = {cls.__name__: cls for cls in ALL_EFFECTS}

PRESETS: dict[str, list[tuple[str, dict]]] = {
    "Nagranie w pokoju": [
        ("Reverb", {"room_size": 0.35, "mix": 0.25}),
    ],
    "Sala koncertowa": [
        ("Delay", {"delay_ms": 45, "gain": 0.6, "mix": 0.2}),
        ("Reverb", {"room_size": 0.95, "mix": 0.45}),
    ],
    "Gitara z lat 50.": [
        ("Delay", {"delay_ms": 110, "gain": 1.0, "mix": 0.35}),
    ],
    "Echo w rytm muzyki": [
        ("Echo", {"delay_ms": 375, "feedback": 0.65, "mix": 0.4}),
        ("Reverb", {"room_size": 0.6, "mix": 0.25}),
    ],
    "Nieskończone echo": [
        ("Echo", {"delay_ms": 500, "feedback": 0.85, "mix": 0.5}),
    ],
    "Gitara elektryczna": [
        ("Distortion", {"drive": 12.0, "mix": 1.0}),
        ("Chorus", {"depth": 0.25, "rate_hz": 0.8, "mix": 0.25}),
        ("Reverb", {"room_size": 0.3, "mix": 0.15}),
    ],
    "Gitara metalowa": [
        ("Distortion", {"drive": 35.0, "mix": 1.0}),
        ("Echo", {"delay_ms": 270, "feedback": 0.3, "mix": 0.2}),
        ("Reverb", {"room_size": 0.45, "mix": 0.2}),
    ],
    "Falujący dźwięk": [
        ("Flanger", {"depth": 0.9, "rate_hz": 0.1, "mix": 0.5}),
    ],
    "Gitara psychodeliczna": [
        ("Phaser", {"stages": 6, "rate_hz": 0.3, "mix": 0.45}),
        ("Reverb", {"room_size": 0.3, "mix": 0.12}),
    ],
    "Ściana dźwięku": [
        ("Distortion", {"drive": 8.0, "mix": 1.0}),
        ("Chorus", {"depth": 1.0, "rate_hz": 0.4, "mix": 0.5}),
        ("Echo", {"delay_ms": 400, "feedback": 0.6, "mix": 0.4}),
        ("Reverb", {"room_size": 1.0, "mix": 0.6}),
    ],
    "Chór": [
        ("Chorus", {"depth": 0.7, "rate_hz": 0.6, "mix": 0.45}),
        ("Reverb", {"room_size": 0.6, "mix": 0.25}),
    ],
    "Organy": [
        ("Tremolo", {"rate_hz": 6.5, "depth": 0.3}),
        ("Chorus", {"depth": 0.4, "rate_hz": 2.5, "mix": 0.35}),
    ],
    "Pulsujący syntezator": [
        ("Tremolo", {"rate_hz": 4.0, "depth": 1.0}),
        ("Echo", {"delay_ms": 375, "feedback": 0.4, "mix": 0.2}),
        ("Reverb", {"room_size": 0.4, "mix": 0.15}),
    ],
    "Muzyka z gier retro": [
        ("Bitcrusher", {"bits": 4, "downsample": 8, "mix": 1.0}),
        ("Tremolo", {"rate_hz": 6.0, "depth": 0.2}),
    ],
    "Stare nagranie": [
        ("Bitcrusher", {"bits": 10, "downsample": 3, "mix": 0.7}),
        ("Tremolo", {"rate_hz": 1.0, "depth": 0.15}),
        ("Reverb", {"room_size": 0.4, "mix": 0.2}),
    ],
    "Zepsuty głośnik": [
        ("Bitcrusher", {"bits": 3, "downsample": 20, "mix": 1.0}),
        ("Distortion", {"drive": 6.0, "mix": 0.7}),
    ],
    "Echo w górach": [
        ("Echo", {"delay_ms": 650, "feedback": 0.45, "mix": 0.35}),
        ("Reverb", {"room_size": 0.85, "mix": 0.3}),
    ],
}


def chain_from_entries(entries: list[tuple[str, dict]], sample_rate: int) -> EffectChain:
    effects = []
    for class_name, values in entries:
        values = dict(values)
        enabled = values.pop("enabled", True)
        effect = EFFECTS_BY_CLASS[class_name](sample_rate, **values)
        effect.enabled = bool(enabled)
        effects.append(effect)
    return EffectChain(effects)


def chain_to_entries(chain: EffectChain) -> list[tuple[str, dict]]:
    entries = []
    for effect in chain.effects:
        values = {p.name: getattr(effect, p.name) for p in effect.params}
        if not effect.enabled:
            values["enabled"] = False
        entries.append((type(effect).__name__, values))
    return entries


def build_chain(preset_name: str, sample_rate: int, presets: dict | None = None) -> EffectChain:
    return chain_from_entries((PRESETS if presets is None else presets)[preset_name], sample_rate)


def _entry_from_json(entry: dict) -> tuple[str, dict]:
    values = dict(entry["params"])
    if not entry.get("enabled", True):
        values["enabled"] = False
    return entry["effect"], values


def load_user_presets(path: str) -> dict[str, list[tuple[str, dict]]]:
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as file:
            data = json.load(file)
        presets = {name: [_entry_from_json(entry) for entry in entries] for name, entries in data.items()}
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise ValueError(f"Nie udało się odczytać presetów z pliku „{os.path.basename(path)}”: {error}") from error
    for name, entries in presets.items():
        for class_name, _ in entries:
            if class_name not in EFFECTS_BY_CLASS:
                raise ValueError(f"Preset „{name}” używa nieznanego efektu „{class_name}”.")
    return presets


def save_user_presets(path: str, presets: dict[str, list[tuple[str, dict]]]) -> None:
    data = {
        name: [
            {
                "effect": class_name,
                "params": {k: v for k, v in values.items() if k != "enabled"},
                "enabled": values.get("enabled", True),
            }
            for class_name, values in entries
        ]
        for name, entries in presets.items()
    }
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
