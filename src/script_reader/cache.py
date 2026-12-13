"""Shared, content-addressed cache of untrimmed synthesis output."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

from .engine import SAMPLE_RATE


def cache_dir() -> Path:
    override = os.environ.get("SCRIPT_READER_CACHE")
    if override:
        return Path(override)
    base = os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache"
    return Path(base) / "script-reader"


def segment_key(text: str, narrator: str, speed: float, engine_name: str, engine_version: str) -> str:
    payload = json.dumps({
        "text": " ".join(text.split()),
        "narrator": narrator,
        "speed": round(speed, 4),
        "engine": engine_name,
        "version": engine_version,
    }, sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()


def _path(key: str) -> Path:
    return cache_dir() / key[:2] / f"{key}.wav"


def has(key: str) -> bool:
    return _path(key).exists()


def get(key: str) -> np.ndarray | None:
    p = _path(key)
    if not p.exists():
        return None
    audio, _ = sf.read(p, dtype="float32")
    return audio


def put(key: str, audio: np.ndarray) -> None:
    """Atomic write: a crash never leaves a half-written segment."""
    p = _path(key)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=p.parent, suffix=".tmp")
    os.close(fd)
    try:
        sf.write(tmp, audio, SAMPLE_RATE, subtype="PCM_16", format="WAV")
        os.replace(tmp, p)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def clear() -> tuple[int, int]:
    d = cache_dir()
    if not d.exists():
        return 0, 0
    files = list(d.rglob("*.wav"))
    size = sum(f.stat().st_size for f in files)
    shutil.rmtree(d)
    return len(files), size
