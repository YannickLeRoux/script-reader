import json

import pytest
from fakes import FakeEngine
from fastapi.testclient import TestClient

from script_reader.jobs import JobRunner
from script_reader.server import create_app

FULL = {"text": "One line.\n\nTwo lines.\n\nThree lines.\n", "overrides": {"format": "wav"}, "kind": "full"}


@pytest.fixture
def client(isolated):
    return TestClient(create_app(JobRunner(FakeEngine, isolated / "w"), root=isolated))


@pytest.fixture
def slow_client(isolated):
    return TestClient(create_app(JobRunner(lambda: FakeEngine(delay=0.3), isolated / "w"), root=isolated))


def stream(client, jid):
    body = client.get(f"/api/render/{jid}/events").text
    return [json.loads(line[6:]) for line in body.splitlines() if line.startswith("data: ")]


def test_check_and_lists(client):
    assert client.get("/api/voices").json()[0]["id"] == "af_heart"
    assert "somatic" in {p["name"] for p in client.get("/api/presets").json()}
    r = client.post("/api/check", json={"text": "Hi there.\n", "overrides": {"speed": 0.9}}).json()
    assert r["ok"] and r["settings"]["speed"] == 0.9


def test_render_stream_and_audio(client):
    jid = client.post("/api/render", json=FULL).json()["id"]
    events = stream(client, jid)
    assert events[0]["type"] == "started" and events[-1]["type"] == "done"
    a = client.get(events[-1]["audio_url"])
    assert a.status_code == 200 and a.headers["content-type"] == "audio/wav"
    assert client.get("/api/render/current").json() is None


def test_events_replay_from_index(client):
    jid = client.post("/api/render", json=FULL).json()["id"]
    all_events = stream(client, jid)
    body = client.get(f"/api/render/{jid}/events", params={"from": 2}).text
    assert len([l for l in body.splitlines() if l.startswith("data: ")]) == len(all_events) - 2


def test_render_errors(client):
    r = client.post("/api/render", json={"text": "Hi.\n\n[pause]\n", "overrides": {}, "kind": "full"})
    assert r.status_code == 400 and r.json()["detail"]["line"] == 3
    r = client.post("/api/render", json={"text": "", "overrides": {}, "kind": "full"})
    assert r.status_code == 400 and "nothing to read" in r.json()["detail"]["message"]
    assert client.get("/api/render/nope/events").status_code == 404
    assert client.get("/api/audio/nope").status_code == 404


def test_busy_and_current(slow_client):
    jid = slow_client.post("/api/render", json=FULL).json()["id"]
    assert slow_client.post("/api/render", json=FULL).status_code == 409
    assert slow_client.get("/api/render/current").json() == {"id": jid, "kind": "full"}
    assert slow_client.get("/api/voice-sample/af_heart").status_code == 409
    assert slow_client.delete(f"/api/render/{jid}").status_code == 204
    assert stream(slow_client, jid)[-1]["type"] == "cancelled"


def test_voice_sample(client):
    r = client.get("/api/voice-sample/af_heart", params={"speed": 0.8})
    assert r.status_code == 200 and r.headers["content-type"] == "audio/wav" and r.content[:4] == b"RIFF"
    assert client.get("/api/voice-sample/zz_nope").status_code == 400


def test_files_outside_home_forbidden(client):
    assert client.get("/api/file", params={"path": "/etc/hostname"}).status_code == 403
    assert client.get("/api/files", params={"dir": "/etc"}).status_code == 403


def test_file_round_trip(client, isolated):
    p = str(isolated / "s.txt")
    assert client.put("/api/file", json={"path": p, "text": "Hi.\n"}).json() == {"path": p}
    assert client.get("/api/file", params={"path": p}).json() == {"path": p, "text": "Hi.\n"}
    assert "s.txt" in [e["name"] for e in client.get("/api/files").json()["entries"]]
    assert client.get("/api/file", params={"path": str(isolated / "gone.txt")}).status_code == 400


def test_static_served(isolated):
    static = isolated / "static"
    static.mkdir()
    (static / "index.html").write_text("<div id=\"root\"></div>")
    c = TestClient(create_app(JobRunner(FakeEngine, isolated / "w"), root=isolated, static_dir=static))
    assert 'id="root"' in c.get("/").text


def test_find_port_skips_taken():
    import socket
    from script_reader.server import find_port
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        s.listen()
        taken = s.getsockname()[1]
        assert find_port(taken) > taken


def test_ui_subcommand_parses():
    from script_reader.cli import build_parser, cmd_ui
    a = build_parser().parse_args(["ui", "--port", "9000", "--no-browser"])
    assert a.func is cmd_ui and a.port == 9000 and a.no_browser
    assert build_parser().parse_args(["ui"]).port == 8765
