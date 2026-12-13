"""HTTP API and static files for the browser UI (`script-reader ui`)."""
from __future__ import annotations

import io
import json
import socket
from pathlib import Path
from typing import Literal

import soundfile as sf
from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel

from . import files, ui_service
from .engine import SAMPLE_RATE
from .jobs import TERMINAL, JobBusy, JobRunner, RenderRequest
from .render import SelectionError
from .script import ScriptError
from .settings import SettingsError

AUDIO_TYPES = {".mp3": "audio/mpeg", ".wav": "audio/wav"}


class CheckBody(BaseModel):
    text: str
    overrides: dict = {}


class RenderBody(BaseModel):
    text: str
    overrides: dict = {}
    kind: Literal["preview", "full"]
    section: str | None = None
    lines: tuple[int, int] | None = None
    reroll: bool = False
    path: str | None = None


class FileBody(BaseModel):
    path: str
    text: str


def _fail(status: int, message: str, line: int | None = None) -> HTTPException:
    return HTTPException(status, detail={"message": message, "line": line})


def _file_error(e: files.FileAccessError) -> HTTPException:
    return _fail(403 if isinstance(e, files.OutsideRoot) else 400, str(e))


def find_port(start: int, host: str = "127.0.0.1", tries: int = 20) -> int:
    for port in range(start, start + tries):
        with socket.socket() as s:
            # Same option uvicorn sets: a port left in TIME_WAIT by a just-stopped server is free.
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind((host, port))
            except OSError:
                continue
            return port
    raise RuntimeError(f"no free port in {start}-{start + tries - 1}")


def create_app(runner: JobRunner, root: Path, static_dir: Path | None = None) -> FastAPI:
    app = FastAPI(title="script-reader")
    # Only answer to our own names: blocks DNS-rebinding pages from reaching the API.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @app.get("/api/voices")
    def voices():
        return ui_service.list_voices()

    @app.get("/api/presets")
    def presets():
        return ui_service.list_presets()

    @app.post("/api/check")
    def check(body: CheckBody):
        return ui_service.check(body.text, body.overrides, runner.engine)

    @app.post("/api/render")
    def start_render(body: RenderBody):
        if body.path is not None:
            try:
                body.path = str(files.render_target(body.path, root))
            except files.FileAccessError as e:
                raise _file_error(e) from None
        try:
            job = runner.start(RenderRequest(**body.model_dump()))
        except ScriptError as e:
            raise _fail(400, e.message, e.line) from None
        except (SettingsError, SelectionError) as e:
            raise _fail(400, str(e)) from None
        except JobBusy as e:
            raise _fail(409, str(e)) from None
        return {"id": job.id}

    @app.get("/api/render/current")
    def current_render():
        job = runner.current()
        return {"id": job.id, "kind": job.kind} if job else None

    def _job(job_id: str):
        job = runner.get(job_id)
        if job is None:
            raise _fail(404, "no such render")
        return job

    @app.get("/api/render/{job_id}/events")
    def render_events(job_id: str, from_: int = Query(0, alias="from", ge=0)):
        job = _job(job_id)

        def gen():
            i = from_
            while True:
                events = job.events_since(i, timeout=15)
                if not events:
                    yield ": keepalive\n\n"
                    continue
                for e in events:
                    yield f"data: {json.dumps(e)}\n\n"
                i += len(events)
                if events[-1]["type"] in TERMINAL:
                    return

        return StreamingResponse(gen(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache"})

    @app.delete("/api/render/{job_id}", status_code=204)
    def cancel_render(job_id: str):
        _job(job_id).cancel()
        return Response(status_code=204)

    @app.get("/api/audio/{job_id}")
    def audio(job_id: str):
        job = _job(job_id)
        if job.status != "done" or job.audio_path is None:
            raise _fail(404, "no audio for this render")
        return FileResponse(job.audio_path, media_type=AUDIO_TYPES[job.audio_path.suffix])

    @app.get("/api/voice-sample/{voice}")
    def voice_sample(voice: str, speed: float = 1.0):
        if runner.busy() or not runner.engine_lock.acquire(blocking=False):
            raise _fail(409, "a render is running; try the sample when it finishes")
        try:
            audio = ui_service.voice_sample(runner.engine, voice, speed)
        except SettingsError as e:
            raise _fail(400, str(e)) from None
        finally:
            runner.engine_lock.release()
        buf = io.BytesIO()
        sf.write(buf, audio, SAMPLE_RATE, format="WAV", subtype="PCM_16")
        return Response(buf.getvalue(), media_type="audio/wav")

    @app.get("/api/files")
    def list_files(dir: str | None = None):
        try:
            return files.list_dir(dir, root)
        except files.FileAccessError as e:
            raise _file_error(e) from None

    @app.get("/api/file")
    def read_file(path: str):
        try:
            return {"path": str(files.inside(path, root)), "text": files.read_text(path, root)}
        except files.FileAccessError as e:
            raise _file_error(e) from None

    @app.put("/api/file")
    def write_file(body: FileBody):
        try:
            return {"path": files.write_text(body.path, body.text, root)}
        except files.FileAccessError as e:
            raise _file_error(e) from None

    if static_dir is not None:
        app.mount("/", StaticFiles(directory=static_dir, html=True), name="ui")
    return app
