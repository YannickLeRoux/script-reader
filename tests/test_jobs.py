import time

import pytest
from fakes import FakeEngine

from script_reader.jobs import JobBusy, JobRunner, RenderRequest
from script_reader.render import SelectionError
from script_reader.script import ScriptError

SCRIPT = "# One\n\nFirst line.\n\n# Two\n\nSecond line.\n\nThird line.\n"
TERMINAL = {"done", "error", "cancelled"}


@pytest.fixture(autouse=True)
def _iso(isolated):
    return isolated


def wait(job, cap=10.0):
    events, end = [], time.monotonic() + cap
    while time.monotonic() < end:
        events += job.events_since(len(events), timeout=0.5)
        if events and events[-1]["type"] in TERMINAL:
            return events
    raise AssertionError(f"job did not finish: {events}")


def test_full_render_writes_next_to_file(tmp_path):
    src = tmp_path / "s.txt"
    src.write_text(SCRIPT)
    r = JobRunner(FakeEngine, tmp_path / "work")
    job = r.start(RenderRequest(SCRIPT, {"format": "wav"}, "full", path=str(src)))
    ev = wait(job)
    assert ev[0]["type"] == "started" and ev[-1]["type"] == "done" and ev[0]["format"] == "wav"
    assert sum(e["type"] == "progress" for e in ev) == 3
    assert any(e["type"] == "assembling" for e in ev)
    assert ev[-1]["output_path"] == str(tmp_path / "s.wav") and (tmp_path / "s.wav").exists()
    assert ev[-1]["audio_url"] == f"/api/audio/{job.id}" and job.status == "done"


def test_preview_section_not_written_next_to_file(tmp_path):
    src = tmp_path / "s.txt"
    src.write_text(SCRIPT)
    job = JobRunner(FakeEngine, tmp_path / "w").start(
        RenderRequest(SCRIPT, {"format": "wav"}, "preview", section="Two", path=str(src)))
    ev = wait(job)
    assert ev[-1]["output_path"] is None and job.audio_path.exists()
    assert not (tmp_path / "s.preview.wav").exists()
    assert ev[0]["total"] == 2


def test_lines_selection_and_reroll(tmp_path):
    e = FakeEngine()
    r = JobRunner(lambda: e, tmp_path / "w")
    for reroll in (False, False, True):
        assert wait(r.start(RenderRequest(SCRIPT, {"format": "wav"}, "preview", lines=(3, 3), reroll=reroll)))[-1]["type"] == "done"
    assert e.calls == ["First line.", "First line."]


def test_busy_then_cancel(tmp_path):
    r = JobRunner(lambda: FakeEngine(delay=0.2), tmp_path / "w")
    job = r.start(RenderRequest(SCRIPT, {"format": "wav"}, "full"))
    with pytest.raises(JobBusy):
        r.start(RenderRequest(SCRIPT, {}, "full"))
    assert r.current() is job and r.get(job.id) is job
    job.cancel()
    assert wait(job)[-1]["type"] == "cancelled" and job.status == "cancelled" and not r.busy()
    assert r.current() is None


@pytest.mark.parametrize("text,kw", [("", {}), (SCRIPT, {"lines": (1, 1)})])
def test_nothing_to_read(tmp_path, text, kw):
    with pytest.raises(SelectionError):
        JobRunner(FakeEngine, tmp_path / "w").start(RenderRequest(text, {}, "preview", **kw))


def test_bad_script_raises_before_starting(tmp_path):
    r = JobRunner(FakeEngine, tmp_path / "w")
    with pytest.raises(ScriptError):
        r.start(RenderRequest("Hi.\n\n[pause]\n", {}, "full"))
    assert not r.busy()


def test_worker_error_becomes_event(tmp_path):
    class Boom(FakeEngine):
        def synthesize(self, *a):
            raise RuntimeError("engine exploded")
    job = JobRunner(Boom, tmp_path / "w").start(RenderRequest(SCRIPT, {"format": "wav"}, "full"))
    ev = wait(job)
    assert ev[-1] == {"type": "error", "message": "engine exploded"} and job.status == "error"


def test_copy_failure_still_delivers_audio(tmp_path):
    folder = tmp_path / "f"
    folder.mkdir()
    src = folder / "s.txt"
    src.write_text(SCRIPT)
    job = JobRunner(lambda: FakeEngine(delay=0.2), tmp_path / "w").start(
        RenderRequest(SCRIPT, {"format": "wav"}, "full", path=str(src)))
    src.unlink()
    folder.rmdir()
    ev = wait(job)
    assert ev[-1]["type"] == "done" and ev[-1]["output_path"] is None
    assert "could not save" in ev[-1]["warning"] and job.audio_path.exists()


def test_old_finished_jobs_and_audio_are_pruned(tmp_path):
    r = JobRunner(FakeEngine, tmp_path / "w", keep=2)
    jobs = [r.start(RenderRequest(SCRIPT, {"format": "wav"}, "preview", lines=(3, 3))) for _ in range(1)]
    wait(jobs[0])
    for _ in range(3):
        j = r.start(RenderRequest(SCRIPT, {"format": "wav"}, "preview", lines=(3, 3)))
        wait(j)
        jobs.append(j)
    assert [r.get(j.id) is not None for j in jobs] == [False, False, True, True]
    assert not jobs[0].audio_path.exists() and jobs[-1].audio_path.exists()
    assert len(list((tmp_path / "w").iterdir())) == 2
