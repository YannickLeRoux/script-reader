# Spec: script-reader v1

Compiled from the [wayfinder map](map.md). Each section points to the ticket that holds the decision. Vocabulary: `GLOSSARY.md`.

## Purpose

A Python CLI that turns an LLM-written **Script** into a **Recording** read by one **Narrator**. It honours exact **Pauses** and adjustable **Speed**. English is required; French is supported through Kokoro's `ff_siwis`. It runs locally on the CPU.

## Runtime ([listening test](issues/04-engine-listening-test.md))

- Engine: Kokoro-82M through the official `kokoro` package (misaki G2P), behind an engine interface (`name`, `version`, `synthesize(text, voice, speed) -> float32 @ 24 kHz`).
- Python 3.13, installed with `uv tool install`. Needs CPU torch, spaCy `en_core_web_sm` as an explicit dependency, and ffmpeg with libmp3lame.
- Kokoro output is **not repeatable**, so synthesis is cached.

## Script format ([format](issues/03-script-format.md), [Tone](issues/06-tone-vocabulary.md))

- UTF-8 text. An optional YAML header goes between the first `---` lines. Keys: `preset`, `narrator`, `speed`, `paragraph_gap`, `format`. Unknown keys are an error.
- Paragraphs are separated by blank lines. One paragraph is one synthesis segment.
- `#` heading lines are **Sections**: they are never spoken and can be selected for preview or re-roll.
- Markers are lowercase and in square brackets, on their own line or inline *between sentences*:
  - `[pause 20s]`, `[pause 1.5s]`, `[pause 2m]`: exact silence that **replaces** the gap at that point. Adjacent Pauses add up. A Pause at the start or end gives leading or trailing silence.
  - `[speed 0.9]`: multiplies the base Speed until the next change. `[speed default]` resets it.
  - `[tone …]` is reserved and is an error in v1.
- A malformed or unknown marker, or a marker in the middle of a sentence, stops the run with an error that gives the line number. Markers are never spoken.
- When a Speed marker splits a paragraph, the parts are joined with a fixed **sentence gap** of 0.5s. *(This was not decided on the map. It's an implementation default.)*

## Settings ([presets](issues/05-presets-and-settings.md), recalibrated by [finishing](issues/09-audio-finishing.md))

- Keys: `narrator`, `speed`, `paragraph_gap`, `format` (`mp3`|`wav`). Language comes from the Narrator prefix (`a` US, `b` UK, `f` French).
- Presets are YAML (`<name>.yaml`). Built-in presets ship with the tool. User presets live in `~/.config/script-reader/presets/` and override built-ins with the same name.
  - `default`: af_heart, 1.0, 1.7s, mp3
  - `somatic`: af_heart, 0.85, 2.4s, mp3
- Preset choice: `--preset` > header `preset:` > `default`. Values: built-in defaults < preset < header < CLI flags.

## Cache ([cache](issues/07-render-cache.md))

- Location: `~/.cache/script-reader/`. Content-addressed. Each segment is stored untrimmed as a 16-bit, 24 kHz mono WAV.
- Key: hash of the normalised text, Narrator, effective Speed, engine name, model version and `kokoro` version.
- Writes are atomic and happen per segment, so an interrupted render resumes. There is no eviction; `cache clear` empties it.
- Re-roll ignores the cache for the selected segments and replaces them.

## Assembly ([finishing](issues/09-audio-finishing.md))

1. Trim each segment to its speech (−45 dBFS threshold, 50ms margin) and apply a 10ms fade-in/out.
2. Join segments with the exact silences from the timeline.
3. Normalise the whole Recording to −16 LUFS integrated and −1.5 dBTP, using ffmpeg `loudnorm` in two passes.
4. Encode: MP3 is mono, 24 kHz, 64 kbps CBR; WAV is 16-bit, 24 kHz, mono. The title tag is the Script's base name, and a comment tag records the Narrator and preset.

## CLI ([CLI](issues/08-cli-surface.md), [guide](issues/10-llm-authoring-guide.md))

| Command | Does |
|---|---|
| `render SCRIPT` | Validates the whole Script, then renders it. Output goes to `<base>.<format>` next to the Script, or to `-o PATH`, and overwrites |
| `render … --section NAME` / `--lines A-B` | Preview only that part, written to `<base>.preview.<format>` |
| `render … --reroll` | Re-synthesise the selection (or the whole Script) |
| `check SCRIPT` | Validate, estimate duration, report segments cached vs. to synthesise |
| `voices` | List Narrators and their languages |
| `presets [NAME]` | List presets, or show one resolved |
| `cache clear` | Empty the cache |
| `guide` | Print the LLM authoring guide |

Settings flags: `--preset --narrator --speed --paragraph-gap --format`. Progress (per segment, with ETA) and a final summary go to stderr.

## LLM authoring guide ([guide](issues/10-llm-authoring-guide.md))

A Markdown file shipped in the package and addressed to the LLM. It covers the format rules, writing for speech and output discipline, plus a short worked example. It is general-purpose.

## Out of scope for v1

Background audio, voice cloning, multiple speakers, a web UI, Tone, pronunciation hints, cloud engines.
