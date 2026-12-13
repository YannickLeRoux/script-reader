"""Parse a Script into a header and a timeline of speech and silence."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import yaml

HEADER_KEYS = {"preset", "narrator", "speed", "paragraph_gap", "format"}
SENTENCE_GAP = 0.5  # seconds between parts of one paragraph split by a Speed marker
SENTENCE_END = re.compile(r"""[.!?:;…]["'”’)]*$""")
MARKER = re.compile(r"\[([^\[\]]*)\]")
DURATION = re.compile(r"^(\d+(?:\.\d+)?)(s|m)$")
SPEED_RANGE = (0.5, 2.0)


class ScriptError(Exception):
    def __init__(self, line: int, message: str):
        super().__init__(f"line {line}: {message}")
        self.line = line
        self.message = message


@dataclass
class Segment:
    """One piece of text synthesised in one go."""
    text: str
    line: int
    speed_factor: float  # multiplier of the base Speed
    section: str | None


@dataclass
class Silence:
    seconds: float
    kind: str  # "pause" | "paragraph_gap" | "sentence_gap"


@dataclass
class Script:
    header: dict
    timeline: list  # of Segment | Silence (paragraph gaps resolved later)
    sections: list[str] = field(default_factory=list)

    @property
    def segments(self) -> list[Segment]:
        return [t for t in self.timeline if isinstance(t, Segment)]


def parse(text: str) -> Script:
    lines = text.splitlines()
    header, body_start = _parse_header(lines)
    tokens, sections = _tokenize(lines, body_start)
    return Script(header=header, timeline=_fold(tokens), sections=sections)


def _parse_header(lines: list[str]) -> tuple[dict, int]:
    if not lines or lines[0].strip() != "---":
        return {}, 0
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            try:
                data = yaml.safe_load("\n".join(lines[1:i])) or {}
            except yaml.YAMLError as e:
                raise ScriptError(1, f"header is not valid YAML: {e}") from None
            if not isinstance(data, dict):
                raise ScriptError(1, "header must be a list of 'key: value' lines")
            unknown = sorted(set(data) - HEADER_KEYS)
            if unknown:
                raise ScriptError(1, f"unknown header key(s): {', '.join(unknown)} "
                                     f"(allowed: {', '.join(sorted(HEADER_KEYS))})")
            return data, i + 1
    raise ScriptError(1, "header opened with '---' but never closed")


def parse_duration(value: str, line: int) -> float:
    m = DURATION.match(value)
    if not m:
        raise ScriptError(line, f"bad pause duration '{value}' (use e.g. 20s, 1.5s, 2m)")
    n = float(m.group(1))
    return n * 60 if m.group(2) == "m" else n


# Token kinds: ("say", text, line), ("pause", secs, line), ("speed", factor|None, line),
# ("para", None, line), ("section", name, line)
def _tokenize(lines: list[str], start: int):
    tokens, sections = [], []
    in_para = False
    for idx in range(start, len(lines)):
        lineno = idx + 1
        raw = lines[idx].strip()
        if not raw:
            if in_para:
                tokens.append(("para", None, lineno))
                in_para = False
            continue
        if raw.startswith("#"):
            name = raw.lstrip("#").strip()
            if not name:
                raise ScriptError(lineno, "empty section heading")
            tokens.append(("para", None, lineno))
            tokens.append(("section", name, lineno))
            sections.append(name)
            in_para = False
            continue
        in_para = True
        _tokenize_line(raw, lineno, tokens)
    return tokens, sections


def _tokenize_line(raw: str, lineno: int, tokens: list) -> None:
    pos = 0
    pending_text = ""
    for m in MARKER.finditer(raw):
        before = raw[pos:m.start()].strip()
        if before:
            pending_text = before
        if pending_text and not SENTENCE_END.search(pending_text):
            raise ScriptError(lineno, f"marker [{m.group(1)}] is in the middle of a sentence")
        if pending_text:
            tokens.append(("say", pending_text, lineno))
            pending_text = ""
        tokens.append(_marker(m.group(1), lineno))
        pos = m.end()
    rest = raw[pos:].strip()
    if "[" in rest or "]" in rest:
        raise ScriptError(lineno, "unmatched '[' or ']'")
    if rest:
        tokens.append(("say", rest, lineno))


def _marker(body: str, lineno: int):
    parts = body.split()
    if not parts:
        raise ScriptError(lineno, "empty marker []")
    name, args = parts[0], parts[1:]
    if name != name.lower():
        raise ScriptError(lineno, f"markers are lowercase: [{body}]")
    if name == "pause":
        if len(args) != 1:
            raise ScriptError(lineno, f"[pause] takes one duration, e.g. [pause 20s]: [{body}]")
        return ("pause", parse_duration(args[0], lineno), lineno)
    if name == "speed":
        if len(args) != 1:
            raise ScriptError(lineno, f"[speed] takes one value, e.g. [speed 0.9]: [{body}]")
        if args[0] == "default":
            return ("speed", None, lineno)
        try:
            factor = float(args[0])
        except ValueError:
            raise ScriptError(lineno, f"bad speed '{args[0]}' (use e.g. 0.9 or default)") from None
        if not SPEED_RANGE[0] <= factor <= SPEED_RANGE[1]:
            raise ScriptError(lineno, f"speed {factor} out of range {SPEED_RANGE[0]}–{SPEED_RANGE[1]}")
        return ("speed", factor, lineno)
    if name == "tone":
        raise ScriptError(lineno, "Tone is not supported by the Kokoro engine")
    raise ScriptError(lineno, f"unknown marker [{body}]")


def _check_sentence_end(buf: list[str], line: int) -> None:
    if buf and not SENTENCE_END.search(buf[-1]):
        raise ScriptError(line, "marker is in the middle of a sentence (previous text has no end punctuation)")


def _fold(tokens) -> list:
    """Turn tokens into a timeline. Paragraph texts that span several lines are joined."""
    timeline: list = []
    speed = 1.0
    section = None
    pause_total = 0.0
    boundary = None  # None | "para" | "sentence"
    last_speech = False
    buf: list[str] = []
    buf_line = 0

    def flush():
        nonlocal buf, last_speech, pause_total, boundary
        if not buf:
            return
        if pause_total > 0:
            timeline.append(Silence(pause_total, "pause"))
        elif last_speech:
            timeline.append(Silence(0.0, "paragraph_gap") if boundary == "para"
                            else Silence(SENTENCE_GAP, "sentence_gap"))
        timeline.append(Segment(" ".join(buf), buf_line, speed, section))
        buf, pause_total, boundary, last_speech = [], 0.0, None, True

    for kind, value, line in tokens:
        if kind == "say":
            if not buf:
                buf_line = line
            buf.append(value)
        elif kind == "pause":
            _check_sentence_end(buf, line)
            flush()
            pause_total += value
        elif kind == "speed":
            _check_sentence_end(buf, line)
            flush()
            if boundary is None and last_speech:
                boundary = "sentence"
            speed = 1.0 if value is None else value
        elif kind == "para":
            flush()
            if last_speech:
                boundary = "para"
        elif kind == "section":
            section = value
    flush()
    if pause_total > 0:
        timeline.append(Silence(pause_total, "pause"))
    return timeline
