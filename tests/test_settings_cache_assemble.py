import numpy as np
import pytest

from script_reader import assemble, cache, render
from script_reader.engine import SAMPLE_RATE
from script_reader.script import parse
from script_reader.settings import SettingsError, resolve


@pytest.fixture(autouse=True)
def isolated_dirs(tmp_path, monkeypatch):
    monkeypatch.setenv("SCRIPT_READER_CACHE", str(tmp_path / "cache"))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    return tmp_path


def test_default_preset():
    s = resolve({}, {})
    assert (s.preset, s.narrator, s.speed, s.paragraph_gap, s.format) == ("default", "af_heart", 1.0, 1.7, "mp3")


def test_precedence_preset_header_cli():
    s = resolve({"preset": "somatic", "speed": 0.9}, {"paragraph_gap": 3.0})
    assert (s.preset, s.speed, s.paragraph_gap) == ("somatic", 0.9, 3.0)
    s = resolve({"preset": "somatic", "speed": 0.9}, {"preset": "default", "speed": 1.1})
    assert (s.preset, s.speed, s.paragraph_gap) == ("default", 1.1, 1.7)


def test_user_preset_overrides_builtin(isolated_dirs):
    d = isolated_dirs / "config" / "script-reader" / "presets"
    d.mkdir(parents=True)
    (d / "somatic.yaml").write_text("speed: 0.7\n")
    assert resolve({"preset": "somatic"}, {}).speed == 0.7


def test_language_from_narrator():
    assert resolve({"narrator": "ff_siwis"}, {}).language == "f"


@pytest.mark.parametrize("header", [{"preset": "nope"}, {"narrator": "zz_x"}, {"format": "ogg"}, {"speed": 9}])
def test_bad_settings(header):
    with pytest.raises(SettingsError):
        resolve(header, {})


def test_cache_key_ignores_whitespace_but_not_speed():
    k = cache.segment_key("Hello  there.", "af_heart", 0.85, "kokoro", "v")
    assert k == cache.segment_key(" Hello there. ", "af_heart", 0.85, "kokoro", "v")
    assert k != cache.segment_key("Hello there.", "af_heart", 0.9, "kokoro", "v")
    assert k != cache.segment_key("Hello there.", "af_bella", 0.85, "kokoro", "v")


def test_cache_roundtrip_and_clear():
    a = (np.sin(np.linspace(0, 100, SAMPLE_RATE)) * 0.5).astype(np.float32)
    cache.put("ab" * 32, a)
    assert cache.has("ab" * 32)
    np.testing.assert_allclose(cache.get("ab" * 32), a, atol=1e-4)
    assert cache.clear()[0] == 1 and not cache.has("ab" * 32)


def test_trim_removes_engine_padding_keeping_margin():
    speech = np.full(SAMPLE_RATE, 0.3, dtype=np.float32)
    padded = np.concatenate([np.zeros(SAMPLE_RATE // 2), speech, np.zeros(SAMPLE_RATE // 2)]).astype(np.float32)
    out = assemble.trim(padded)
    margin = int(assemble.TRIM_MARGIN_S * SAMPLE_RATE)
    assert len(out) == SAMPLE_RATE + 2 * margin


class FakeEngine:
    name, version = "fake", "1"

    def __init__(self):
        self.calls = []

    def synthesize(self, text, voice, speed):
        self.calls.append(text)
        tone = np.full(SAMPLE_RATE // 2, 0.3, dtype=np.float32)
        pad = np.zeros(SAMPLE_RATE // 4, dtype=np.float32)
        return np.concatenate([pad, tone, pad])


def test_pauses_are_exact_after_assembly_and_cache_is_reused():
    script = parse("A.\n\n[pause 2s]\n\nB.\n\nC.\n")
    settings = resolve({}, {"paragraph_gap": 1.0})
    eng = FakeEngine()
    plan = render.build_plan(script.timeline, settings, eng)
    assert plan.items[1] == 2.0 and plan.items[3] == 1.0
    stats = render.synthesize(plan, eng, settings)
    assert stats["synthesised"] == 3
    audio = render.assemble_plan(plan)
    seg = SAMPLE_RATE // 2 + 2 * int(assemble.TRIM_MARGIN_S * SAMPLE_RATE)
    assert len(audio) == 3 * seg + 3 * SAMPLE_RATE
    assert render.synthesize(plan, eng, settings)["synthesised"] == 0
    assert render.synthesize(plan, eng, settings, reroll=True)["synthesised"] == 3


def test_selection_by_section_and_lines():
    script = parse("# One\n\nA.\n\n# Two\n\nB.\n\n[pause 3s]\n\nC.\n")
    sel = render.select(script.timeline, section="two")
    assert [t.text for t in sel if hasattr(t, "text")] == ["B.", "C."]
    sel = render.select(script.timeline, lines=(3, 3))
    assert [t.text for t in sel if hasattr(t, "text")] == ["A."]
    with pytest.raises(render.SelectionError):
        render.select(script.timeline, section="three")
