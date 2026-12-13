"""The engine seam. v1 has one engine: Kokoro via the official `kokoro` package."""
from __future__ import annotations

import warnings
from importlib.metadata import version
from typing import Protocol

import numpy as np

SAMPLE_RATE = 24_000


class Engine(Protocol):
    name: str
    version: str  # model + package version; part of the cache key

    def synthesize(self, text: str, voice: str, speed: float) -> np.ndarray: ...


class KokoroEngine:
    name = "kokoro"
    model = "hexgrad/Kokoro-82M"

    def __init__(self):
        self.version = f"Kokoro-82M-v1.0/kokoro-{version('kokoro')}"
        self._pipelines = {}

    def _pipeline(self, lang: str):
        if lang not in self._pipelines:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                from kokoro import KPipeline
                self._pipelines[lang] = KPipeline(lang_code=lang, repo_id=self.model)
        return self._pipelines[lang]

    def synthesize(self, text: str, voice: str, speed: float) -> np.ndarray:
        pipe = self._pipeline(voice[0])
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            chunks = [a.numpy() for _, _, a in pipe(text, voice=voice, speed=speed) if a is not None]
        if not chunks:
            raise RuntimeError(f"engine produced no audio for: {text!r}")
        return np.concatenate(chunks).astype(np.float32)
