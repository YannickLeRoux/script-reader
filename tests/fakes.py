"""Test doubles shared by the UI tests."""
import time

import numpy as np

from script_reader.engine import SAMPLE_RATE


class FakeEngine:
    name = "fake"
    version = "1"

    def __init__(self, delay: float = 0.0):
        self.delay = delay
        self.calls: list[str] = []

    def synthesize(self, text: str, voice: str, speed: float) -> np.ndarray:
        if self.delay:
            time.sleep(self.delay)
        self.calls.append(text)
        t = np.arange(int(0.5 * SAMPLE_RATE)) / SAMPLE_RATE
        return (0.1 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)  # half a second of tone
