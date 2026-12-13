"""Presets and the resolution of settings: defaults < preset < header < CLI."""
from __future__ import annotations

import os
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

import yaml

from .voices import VOICES

SETTING_KEYS = ("narrator", "speed", "paragraph_gap", "format")
FORMATS = ("mp3", "wav")
DEFAULTS = {"narrator": "af_heart", "speed": 1.0, "paragraph_gap": 1.7, "format": "mp3"}


class SettingsError(Exception):
    pass


@dataclass(frozen=True)
class Settings:
    preset: str
    narrator: str
    speed: float
    paragraph_gap: float
    format: str

    @property
    def language(self) -> str:
        return VOICES[self.narrator][0]


def user_preset_dir() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(base) / "script-reader" / "presets"


def _builtin_presets() -> dict[str, Path]:
    pkg = resources.files("script_reader") / "presets"
    return {p.name.removesuffix(".yaml"): Path(str(p)) for p in pkg.iterdir() if p.name.endswith(".yaml")}


def available_presets() -> dict[str, tuple[str, Path]]:
    """name -> (origin, path); user presets override built-ins."""
    found = {n: ("built-in", p) for n, p in _builtin_presets().items()}
    d = user_preset_dir()
    if d.is_dir():
        for p in sorted(d.glob("*.yaml")):
            found[p.stem] = ("user", p)
    return found


def load_preset(name: str) -> dict:
    presets = available_presets()
    if name not in presets:
        raise SettingsError(f"unknown preset '{name}' (available: {', '.join(sorted(presets))})")
    data = yaml.safe_load(presets[name][1].read_text()) or {}
    if not isinstance(data, dict):
        raise SettingsError(f"preset '{name}' must be a list of 'key: value' lines")
    unknown = sorted(set(data) - set(SETTING_KEYS))
    if unknown:
        raise SettingsError(f"preset '{name}': unknown key(s) {', '.join(unknown)}")
    return data


def resolve(header: dict, cli: dict) -> Settings:
    """cli holds only the flags the user actually passed (None-valued ones are ignored)."""
    cli = {k: v for k, v in cli.items() if v is not None}
    preset = cli.get("preset") or header.get("preset") or "default"
    values = dict(DEFAULTS)
    for layer in (load_preset(preset), header, cli):
        values.update({k: layer[k] for k in SETTING_KEYS if k in layer})
    return validate(preset, values)


def validate(preset: str, v: dict) -> Settings:
    if v["narrator"] not in VOICES:
        raise SettingsError(f"unknown narrator '{v['narrator']}' (see `script-reader voices`)")
    try:
        speed, gap = float(v["speed"]), float(v["paragraph_gap"])
    except (TypeError, ValueError):
        raise SettingsError("speed and paragraph_gap must be numbers") from None
    if not 0.5 <= speed <= 2.0:
        raise SettingsError(f"speed {speed} out of range 0.5–2.0")
    if not 0 <= gap <= 60:
        raise SettingsError(f"paragraph_gap {gap} out of range 0–60 seconds")
    if v["format"] not in FORMATS:
        raise SettingsError(f"format must be one of {', '.join(FORMATS)}")
    return Settings(preset, v["narrator"], speed, gap, v["format"])
