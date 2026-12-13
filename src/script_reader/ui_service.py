"""What the browser UI asks of the core: voices, presets, live checking, voice samples."""
from __future__ import annotations

import numpy as np

from . import assemble, cache, render
from .engine import Engine
from .script import ScriptError, parse
from .settings import SettingsError, available_presets, load_preset, resolve
from .voices import LANGUAGES, VOICES

OVERRIDE_KEYS = ("preset", "narrator", "speed", "paragraph_gap", "format")
GRADE_ORDER = ("A", "A-", "B+", "B", "B-", "C+", "C", "C-", "D+", "D", "D-", "F+", "F")
_SAMPLE_EN = "Take a slow breath, and let your shoulders soften."
SAMPLE_TEXT = {
    "a": _SAMPLE_EN,
    "b": _SAMPLE_EN,
    "f": "Prenez une lente respiration, et laissez vos épaules se détendre.",
}


def clean_overrides(raw: dict | None) -> dict:
    return {k: v for k, v in (raw or {}).items() if k in OVERRIDE_KEYS and v is not None}


def list_voices() -> list[dict]:
    langs = list(LANGUAGES)
    voices = [
        {
            "id": vid,
            "language": lang,
            "language_label": LANGUAGES[lang],
            "gender": "female" if vid[1] == "f" else "male",
            "grade": grade,
        }
        for vid, (lang, grade) in VOICES.items()
    ]
    voices.sort(key=lambda v: (langs.index(v["language"]), GRADE_ORDER.index(v["grade"]), v["id"]))
    return voices


def list_presets() -> list[dict]:
    return [
        {"name": name, "origin": origin, "values": load_preset(name)}
        for name, (origin, _) in sorted(available_presets().items())
    ]


def check(text: str, overrides: dict, engine: Engine) -> dict:
    try:
        script = parse(text)
        settings = resolve(script.header, clean_overrides(overrides))
    except ScriptError as e:
        return {"ok": False, "error": {"line": e.line, "message": e.message}}
    except SettingsError as e:
        return {"ok": False, "error": {"line": None, "message": str(e)}}
    plan = render.build_plan(script.timeline, settings, engine)
    return {
        "ok": True,
        "settings": {k: getattr(settings, k) for k in OVERRIDE_KEYS},
        "header": script.header,
        "sections": script.sections,
        "segments": len(plan.segments),
        "cached": sum(cache.has(p.key) for p in plan.segments),
        "estimate_seconds": render.estimate_seconds(plan),
    }


def voice_sample(engine: Engine, narrator: str, speed: float) -> np.ndarray:
    if narrator not in VOICES:
        raise SettingsError(f"unknown narrator '{narrator}'")
    text = SAMPLE_TEXT[VOICES[narrator][0]]
    key = cache.segment_key(text, narrator, speed, engine.name, engine.version)
    audio = cache.get(key)
    if audio is None:
        audio = engine.synthesize(text, narrator, speed)
        cache.put(key, audio)
    return assemble.fade(assemble.trim(audio))
