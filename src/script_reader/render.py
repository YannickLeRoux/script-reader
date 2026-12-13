"""Orchestration: Script + Settings -> plan -> cached synthesis -> assembled Recording."""
from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from . import assemble, cache
from .engine import SAMPLE_RATE, Engine
from .script import Script, Segment, Silence
from .settings import Settings

WORDS_PER_SECOND = 2.5  # rough speaking rate at speed 1.0, for estimates only


class SelectionError(Exception):
    pass


@dataclass
class PlannedSegment:
    segment: Segment
    speed: float
    key: str


@dataclass
class Plan:
    items: list  # PlannedSegment | float (seconds of silence)

    @property
    def segments(self) -> list[PlannedSegment]:
        return [i for i in self.items if isinstance(i, PlannedSegment)]

    @property
    def silence_seconds(self) -> float:
        return sum(i for i in self.items if isinstance(i, float))


def parse_lines(spec: str) -> tuple[int, int]:
    try:
        a, _, b = spec.partition("-")
        lo, hi = int(a), int(b or a)
    except ValueError:
        raise SelectionError(f"bad --lines '{spec}' (use N or A-B)") from None
    if lo < 1 or hi < lo:
        raise SelectionError(f"bad --lines '{spec}'")
    return lo, hi


def select(timeline: list, section: str | None = None, lines: tuple[int, int] | None = None) -> list:
    """Contiguous slice of the timeline from the first to the last matching Segment."""
    if section is None and lines is None:
        return timeline

    def match(seg: Segment) -> bool:
        if section is not None and (seg.section or "").casefold() != section.casefold():
            return False
        return lines is None or lines[0] <= seg.line <= lines[1]

    idx = [i for i, t in enumerate(timeline) if isinstance(t, Segment) and match(t)]
    if not idx:
        what = f"section '{section}'" if section else ""
        what += (" and " if what and lines else "") + (f"lines {lines[0]}-{lines[1]}" if lines else "")
        raise SelectionError(f"nothing to read in {what}")
    return timeline[idx[0]: idx[-1] + 1]


def build_plan(timeline: list, settings: Settings, engine: Engine) -> Plan:
    items: list = []
    for t in timeline:
        if isinstance(t, Segment):
            speed = round(settings.speed * t.speed_factor, 4)
            key = cache.segment_key(t.text, settings.narrator, speed, engine.name, engine.version)
            items.append(PlannedSegment(t, speed, key))
        elif isinstance(t, Silence):
            items.append(float(settings.paragraph_gap if t.kind == "paragraph_gap" else t.seconds))
    return Plan(items)


def estimate_seconds(plan: Plan) -> float:
    speech = sum(len(p.segment.text.split()) / (WORDS_PER_SECOND * p.speed) for p in plan.segments)
    return speech + plan.silence_seconds


Progress = Callable[[int, int, str, PlannedSegment, float | None], None]


def synthesize(plan: Plan, engine: Engine, settings: Settings, reroll: bool = False,
               progress: Progress | None = None) -> dict:
    """Fill the cache for every planned segment. Returns counts."""
    todo = [p for p in plan.segments if reroll or not cache.has(p.key)]
    todo_keys = {p.key for p in todo}
    total = len(plan.segments)
    done_synth, spent = 0, 0.0
    seen: set[str] = set()
    for n, p in enumerate(plan.segments, 1):
        if p.key in todo_keys and p.key not in seen:
            t0 = time.perf_counter()
            audio = engine.synthesize(p.segment.text, settings.narrator, p.speed)
            cache.put(p.key, audio)
            spent += time.perf_counter() - t0
            done_synth += 1
            seen.add(p.key)
            remaining = len(todo_keys) - done_synth
            eta = spent / done_synth * remaining
            if progress:
                progress(n, total, "synth", p, eta)
        elif progress:
            progress(n, total, "cached", p, None)
    return {"synthesised": done_synth, "cached": total - done_synth, "synth_seconds": spent}


def assemble_plan(plan: Plan) -> "np.ndarray":
    parts = []
    for item in plan.items:
        if isinstance(item, PlannedSegment):
            audio = cache.get(item.key)
            if audio is None:
                raise RuntimeError(f"segment missing from cache (line {item.segment.line})")
            parts.append(assemble.fade(assemble.trim(audio)))
        else:
            parts.append(assemble.silence(item))
    return assemble.join(parts)


def output_path(script_path: Path, fmt: str, out: Path | None, preview: bool) -> Path:
    if out is not None:
        return out
    suffix = f".preview.{fmt}" if preview else f".{fmt}"
    return script_path.with_name(script_path.stem + suffix)


def recording_seconds(audio) -> float:
    return len(audio) / SAMPLE_RATE
