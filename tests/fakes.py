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
        return np.full(int(0.3 * SAMPLE_RATE), 0.1, dtype=np.float32)
