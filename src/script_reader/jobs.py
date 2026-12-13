"""Background renders for the browser UI: one at a time, with progress events and cancel."""
from __future__ import annotations

import shutil
import threading
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Literal

from . import render
from .assemble import encode
from .engine import Engine
from .script import parse
from .settings import Settings, resolve
from .ui_service import clean_overrides

TERMINAL = ("done", "error", "cancelled")


@dataclass
class RenderRequest:
    text: str
    overrides: dict
    kind: Literal["preview", "full"]
    section: str | None = None
    lines: tuple[int, int] | None = None
    reroll: bool = False
    path: str | None = None


class JobBusy(Exception):
    pass


class _Cancelled(Exception):
    pass


class Job:
    def __init__(self, kind: str):
        self.id = uuid.uuid4().hex
        self.kind = kind
        self.status = "running"
        self.audio_path: Path | None = None
        self.output_path: Path | None = None
        self._events: list[dict] = []
        self._cond = threading.Condition()
        self._cancel = threading.Event()

    def cancel(self) -> None:
        self._cancel.set()

    @property
    def cancelled(self) -> bool:
        return self._cancel.is_set()

    def emit(self, event: dict) -> None:
        with self._cond:
            if event["type"] in TERMINAL:
                self.status = event["type"]
            self._events.append(event)
            self._cond.notify_all()

    def events_since(self, index: int, timeout: float) -> list[dict]:
        with self._cond:
            self._cond.wait_for(lambda: len(self._events) > index, timeout=timeout)
            return list(self._events[index:])


class JobRunner:
    def __init__(self, engine_factory: Callable[[], Engine], workdir: Path, keep: int = 20):
        """keep: how many renders (with their audio) to hold on to; older finished ones are dropped."""
        self.keep = keep
        self._engine_factory = engine_factory
        self._engine: Engine | None = None
        self.workdir = Path(workdir)
        self.engine_lock = threading.Lock()
        self._lock = threading.Lock()
        self._jobs: dict[str, Job] = {}
        self._current: Job | None = None

    @property
    def engine(self) -> Engine:
        with self._lock:
            if self._engine is None:
                self._engine = self._engine_factory()
            return self._engine

    def get(self, job_id: str) -> Job | None:
        return self._jobs.get(job_id)

    def current(self) -> Job | None:
        return self._current

    def busy(self) -> bool:
        return self._current is not None

    def start(self, req: RenderRequest) -> Job:
        engine = self.engine
        script = parse(req.text)
        settings = resolve(script.header, clean_overrides(req.overrides))
        timeline = render.select(script.timeline, req.section, req.lines)
        plan = render.build_plan(timeline, settings, engine)
        if not plan.segments:
            raise render.SelectionError("nothing to read")
        with self._lock:
            if self._current is not None:
                raise JobBusy("a render is already running")
            self._prune()
            job = Job(req.kind)
            self._jobs[job.id] = job
            self._current = job
        threading.Thread(target=self._run, args=(job, req, plan, settings, engine), daemon=True).start()
        return job

    def _prune(self) -> None:
        """Drop the oldest finished renders and their audio, leaving room for one more. Caller holds _lock."""
        finished = [j for j in self._jobs.values() if j.status != "running"]
        for old in finished[: max(0, len(finished) - (self.keep - 1))]:
            del self._jobs[old.id]
            if old.audio_path is not None:
                old.audio_path.unlink(missing_ok=True)

    def _finish(self, job: Job, event: dict) -> None:
        with self._lock:
            if self._current is job:
                self._current = None
        job.emit(event)

    def _run(self, job: Job, req: RenderRequest, plan: render.Plan, settings: Settings, engine: Engine) -> None:
        def progress(n, total, kind, p, eta):
            if job.cancelled:
                raise _Cancelled
            job.emit({"type": "progress", "n": n, "total": total, "kind": kind,
                      "line": p.segment.line, "text": p.segment.text, "eta": eta})

        try:
            job.emit({"type": "started", "total": len(plan.segments), "kind": req.kind,
                      "narrator": settings.narrator, "speed": settings.speed, "format": settings.format})
            with self.engine_lock:
                stats = render.synthesize(plan, engine, settings, reroll=req.reroll, progress=progress)
            if job.cancelled:
                raise _Cancelled
            job.emit({"type": "assembling"})
            audio = render.assemble_plan(plan)
            self.workdir.mkdir(parents=True, exist_ok=True)
            job.audio_path = self.workdir / f"{job.id}.{settings.format}"
            title = Path(req.path).stem if req.path else "recording"
            encode(audio, job.audio_path, settings.format, title=title,
                   comment=f"narrator={settings.narrator}; preset={settings.preset}; speed={settings.speed}")
            warning = None
            if req.kind == "full" and req.path:
                target = render.output_path(Path(req.path), settings.format, None, False)
                try:
                    shutil.copyfile(job.audio_path, target)
                    job.output_path = target
                except OSError as e:
                    warning = f"could not save next to the Script ({e.strerror}); use Download instead"
            self._finish(job, {
                "type": "done",
                "seconds": render.recording_seconds(audio),
                "audio_url": f"/api/audio/{job.id}",
                "output_path": str(job.output_path) if job.output_path else None,
                "synthesised": stats["synthesised"],
                "cached": stats["cached"],
                "warning": warning,
            })
        except _Cancelled:
            self._finish(job, {"type": "cancelled"})
        except Exception as e:  # surfaced to the page, never swallowed
            self._finish(job, {"type": "error", "message": str(e)})
