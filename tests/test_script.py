from pathlib import Path

import pytest

from script_reader.script import SENTENCE_GAP, ScriptError, Segment, Silence, parse

EXAMPLE = Path(__file__).parents[1] / "examples" / "example.txt"


def shape(script):
    out = []
    for t in script.timeline:
        if isinstance(t, Segment):
            out.append(("say", t.text, t.speed_factor))
        else:
            out.append((t.kind, t.seconds))
    return out


def test_paragraphs_get_paragraph_gaps():
    s = parse("One.\n\nTwo.\n")
    assert shape(s) == [("say", "One.", 1.0), ("paragraph_gap", 0.0), ("say", "Two.", 1.0)]


def test_pause_replaces_gap_and_adjacent_pauses_sum():
    s = parse("One.\n\n[pause 20s]\n\n[pause 10s]\n\nTwo.\n")
    assert shape(s) == [("say", "One.", 1.0), ("pause", 30.0), ("say", "Two.", 1.0)]


def test_leading_and_trailing_pauses():
    s = parse("[pause 2s]\n\nOne.\n\n[pause 1.5s]\n")
    assert shape(s) == [("pause", 2.0), ("say", "One.", 1.0), ("pause", 1.5)]


def test_minutes():
    assert shape(parse("A.\n\n[pause 2m]\n\nB."))[1] == ("pause", 120.0)


def test_inline_pause_splits_paragraph():
    s = parse("Stay there. [pause 3s] And now, stop.\n")
    assert shape(s) == [("say", "Stay there.", 1.0), ("pause", 3.0), ("say", "And now, stop.", 1.0)]


def test_speed_is_stateful_and_resets():
    s = parse("A.\n\n[speed 0.8]\n\nB.\n\nC.\n\n[speed default]\n\nD.\n")
    assert [t.speed_factor for t in s.segments] == [1.0, 0.8, 0.8, 1.0]
    assert all(t.kind == "paragraph_gap" for t in s.timeline if isinstance(t, Silence))


def test_inline_speed_uses_sentence_gap():
    s = parse("A. [speed 0.8] B.\n")
    assert shape(s) == [("say", "A.", 1.0), ("sentence_gap", SENTENCE_GAP), ("say", "B.", 0.8)]


def test_sections_not_spoken_and_tagged():
    s = parse("# Lying down\n\nA.\n\n# Standing\nB.\n")
    assert [t.text for t in s.segments] == ["A.", "B."]
    assert [t.section for t in s.segments] == ["Lying down", "Standing"]
    assert s.sections == ["Lying down", "Standing"]


def test_segment_line_numbers_account_for_header():
    s = parse("---\npreset: somatic\n---\n\nHello.\n")
    assert s.header == {"preset": "somatic"}
    assert s.segments[0].line == 5


@pytest.mark.parametrize("text,line,fragment", [
    ("A.\n\n[pase 2s]\n", 3, "unknown marker"),
    ("A.\n\n[pause 2]\n", 3, "bad pause duration"),
    ("A.\n\n[Pause 2s]\n", 3, "lowercase"),
    ("A.\n\n[tone calm]\n", 3, "Tone is not supported"),
    ("Stay there [pause 2s] now.\n", 1, "middle of a sentence"),
    ("Stay there\n[pause 2s]\n", 2, "middle of a sentence"),
    ("A [b.\n", 1, "unmatched"),
    ("A.\n\n[speed 5]\n", 3, "out of range"),
    ("---\nvoice: x\n---\nA.\n", 1, "unknown header key"),
    ("---\npreset: x\nA.\n", 1, "never closed"),
])
def test_errors_have_line_numbers(text, line, fragment):
    with pytest.raises(ScriptError) as e:
        parse(text)
    assert e.value.line == line
    assert fragment in e.value.message


def test_example_script_is_valid():
    s = parse(EXAMPLE.read_text())
    assert s.header == {"preset": "somatic", "speed": 0.8}
    assert s.sections == ["Lying down", "Standing", "Free movement", "Closing"]
    pauses = [t.seconds for t in s.timeline if isinstance(t, Silence) and t.kind == "pause"]
    assert len(pauses) == 38 and sum(pauses) == 1136
    assert isinstance(s.timeline[-1], Silence) and s.timeline[-1].seconds == 30
