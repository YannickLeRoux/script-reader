import pytest
from fakes import FakeEngine

from script_reader.ui_service import check, clean_overrides, list_presets, list_voices, voice_sample


@pytest.fixture(autouse=True)
def _iso(isolated):
    return isolated


def test_voices_grouped_and_ranked():
    v = list_voices()
    assert v[0]["id"] == "af_heart" and v[0]["gender"] == "female" and v[0]["language_label"] == "English (US)"
    assert [x["language"] for x in v] == sorted(x["language"] for x in v)
    assert next(x for x in v if x["id"] == "am_fenrir")["gender"] == "male"


def test_presets_listed():
    assert {p["name"] for p in list_presets()} >= {"default", "somatic"}


def test_check_ok_applies_overrides_over_header():
    r = check("---\nspeed: 0.8\n---\n# A\n\nHello there.\n", {"speed": 1.2}, FakeEngine())
    assert r["ok"] and r["settings"]["speed"] == 1.2 and r["header"] == {"speed": 0.8}
    assert r["sections"] == ["A"] and r["segments"] == 1 and r["cached"] == 0


def test_check_script_error_has_line():
    r = check("Hello.\n\n[pause]\n", {}, FakeEngine())
    assert r["ok"] is False and r["error"]["line"] == 3 and "pause" in r["error"]["message"]


def test_check_settings_error_has_no_line():
    r = check("---\nnarrator: zz_nope\n---\nHi.\n", {}, FakeEngine())
    assert not r["ok"] and r["error"]["line"] is None and "zz_nope" in r["error"]["message"]


def test_clean_overrides_drops_unknown_and_none():
    assert clean_overrides({"speed": 0.9, "format": None, "evil": 1}) == {"speed": 0.9}


def test_voice_sample_is_cached():
    e = FakeEngine()
    a = voice_sample(e, "af_heart", 1.0)
    b = voice_sample(e, "af_heart", 1.0)
    assert len(e.calls) == 1 and len(a) == len(b) > 0
