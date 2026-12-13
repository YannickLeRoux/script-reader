"""Turn cached segments + silences into a finished Recording."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

from .engine import SAMPLE_RATE

TRIM_THRESHOLD_DB = -45.0
TRIM_MARGIN_S = 0.05
FADE_S = 0.010
TARGET_LUFS = -16.0
TARGET_TP = -1.5
TARGET_LRA = 11.0


class AssemblyError(Exception):
    pass


def trim(audio: np.ndarray) -> np.ndarray:
    """Cut the engine's own leading/trailing near-silence, keeping a small margin."""
    thr = 10 ** (TRIM_THRESHOLD_DB / 20)
    loud = np.flatnonzero(np.abs(audio) > thr)
    if loud.size == 0:
        return np.zeros(0, dtype=np.float32)
    margin = int(TRIM_MARGIN_S * SAMPLE_RATE)
    start = max(0, loud[0] - margin)
    end = min(len(audio), loud[-1] + 1 + margin)
    return audio[start:end].astype(np.float32)


def fade(audio: np.ndarray) -> np.ndarray:
    n = min(int(FADE_S * SAMPLE_RATE), len(audio) // 2)
    if n == 0:
        return audio
    out = audio.copy()
    ramp = np.linspace(0.0, 1.0, n, dtype=np.float32)
    out[:n] *= ramp
    out[-n:] *= ramp[::-1]
    return out


def silence(seconds: float) -> np.ndarray:
    return np.zeros(int(round(seconds * SAMPLE_RATE)), dtype=np.float32)


def join(parts: list[np.ndarray]) -> np.ndarray:
    return np.concatenate(parts) if parts else np.zeros(0, dtype=np.float32)


def encode(audio: np.ndarray, out: Path, fmt: str, title: str, comment: str) -> None:
    """Loudness-normalise (two-pass loudnorm) and encode with ffmpeg."""
    if not shutil.which("ffmpeg"):
        raise AssemblyError("ffmpeg not found on PATH")
    with tempfile.TemporaryDirectory() as td:
        raw = Path(td) / "raw.wav"
        sf.write(raw, audio, SAMPLE_RATE, subtype="FLOAT")
        base = f"loudnorm=I={TARGET_LUFS}:TP={TARGET_TP}:LRA={TARGET_LRA}"
        measure = subprocess.run(
            ["ffmpeg", "-hide_banner", "-nostats", "-i", str(raw), "-af", f"{base}:print_format=json", "-f", "null", "-"],
            capture_output=True, text=True)
        m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", measure.stderr)
        if measure.returncode != 0 or not m:
            raise AssemblyError(f"loudness measurement failed:\n{measure.stderr[-2000:]}")
        st = json.loads(m.group(0))
        second = (f"{base}:measured_I={st['input_i']}:measured_TP={st['input_tp']}:"
                  f"measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:"
                  f"offset={st['target_offset']}:linear=true")
        codec = ["-c:a", "libmp3lame", "-b:a", "64k"] if fmt == "mp3" else ["-c:a", "pcm_s16le"]
        tmp_out = Path(td) / f"out.{fmt}"
        enc = subprocess.run(
            ["ffmpeg", "-hide_banner", "-nostats", "-y", "-i", str(raw), "-af", second,
             "-ac", "1", "-ar", str(SAMPLE_RATE), *codec,
             "-metadata", f"title={title}", "-metadata", f"comment={comment}", str(tmp_out)],
            capture_output=True, text=True)
        if enc.returncode != 0:
            raise AssemblyError(f"encoding failed:\n{enc.stderr[-2000:]}")
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(tmp_out), out)
