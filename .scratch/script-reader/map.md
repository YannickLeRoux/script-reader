# Map: Script Reader

Label: wayfinder:map

## Destination

A build-ready spec for a v1 Python CLI that turns an LLM-written **Script** into a **Recording** read by one **Narrator**, honouring **Pauses** and parametrised **Speed** (Tone deferred: see Out of scope): English required, French nice-to-have, running on Kokoro-82M (local, CPU-only) behind an engine seam that admits other engines later.

## Notes

- Domain: text-to-speech audio production. First use case is guided somatic practice (long pauses, slow calm delivery), but the tool must stay general-purpose.
- Vocabulary: use `GLOSSARY.md` (Script, Narrator, Pause, Tone, Speed, Recording). Grilling tickets also call the `domain-modeling` skill.
- Standing decisions from charting (2026-12-12):
  - Planning only: the map ends at a spec; building happens after.
  - 2026-12-12: destination reached. [spec.md](spec.md) written, and v1 built at the user's request (`src/script_reader/`, installed with `uv tool install`). The example Script gained a header and Sections.
  - One Narrator per Recording (no multi-speaker).
  - Scripts are LLM-generated, so markup can be strict and machine-friendly.
  - Settings: presets + Script header, CLI flags override both; mid-Script Speed changes are inline markers.
  - Local-first, CPU-only (no usable GPU); cloud engines pluggable later.
  - Engine: **Kokoro-82M**, chosen by the user on 2026-12-12 from the research shortlist (no cross-engine listening test).
  - Python **3.13** (uv-managed; `kokoro` does not support 3.14) + ffmpeg. MP3 default, WAV optional, Scripts up to ~1 hour.
  - Incremental re-render: only changed parts of a Script are re-synthesised.

## Decisions so far

<!-- one line per resolved ticket: [title](issues/NN-slug.md): gist -->
- [What goes in the LLM authoring guide?](issues/10-llm-authoring-guide.md): Markdown guide shipped with the tool, printed by new `script-reader guide`; addressed to the LLM; format + writing-for-speech + output-only rules; short worked example; general-purpose.
- [How is the Recording finished?](issues/09-audio-finishing.md): trim Kokoro's ~1s edge padding per segment (so Pauses are exact) → preset gaps recalibrated to somatic 2.4s / default 1.7s; 10ms seam fades; whole-Recording loudnorm −16 LUFS / −1.5 dBTP; MP3 mono 24 kHz 64 kbps; title = file name.
- [What commands does the CLI offer?](issues/08-cli-surface.md): `script-reader` (uv tool, Py 3.13) with `render`/`check`/`voices`/`presets`/`cache clear`; output next to Script; `--section`/`--lines` preview to `.preview` file; `--reroll`; full validation before synthesis; stderr progress + summary.
- [How does the render cache work?](issues/07-render-cache.md): shared content-addressed WAV cache in `~/.cache/script-reader/` keyed by text+Narrator+effective Speed+engine/model/package versions; assembly always re-runs; re-roll by line/range/Section; atomic per-segment writes give crash resume; manual clear only.
- [Which Tone names exist in v1?](issues/06-tone-vocabulary.md): none. Kokoro has no Tone control, so `[tone …]` is reserved and errors in v1; Tone control moved out of scope.
- [How are presets and settings structured?](issues/05-presets-and-settings.md): keys `narrator`/`speed`/`paragraph_gap`/`format` shared by YAML presets, header and CLI flags; built-in `default` + `somatic` presets, user overrides in `~/.config/script-reader/presets/`; defaults < preset < header < CLI, inline speed multiplies base; language derived from Narrator.
- [Which Kokoro voices and Speed sound right?](issues/04-engine-listening-test.md): Narrator `af_heart`, somatic base Speed 0.85, paragraph gap 1.5s (heard as ~2.4s; see finishing), one paragraph = one segment, French via `ff_siwis` OK; run official `kokoro` in a uv Python 3.13 venv (sherpa-onnx drops unknown words); ~0.35× real time, ~2.9 GB RAM; output not repeatable → cache audio.
- [What is the Script format?](issues/03-script-format.md): plain text + blank-line paragraphs (preset-set gap), unspoken `#` Section headings, optional YAML header, lowercase `[pause 20s|1.5s|2m]` (exact, replaces gap, adjacent sum), stateful `[speed 0.85]`/`[tone name]` between sentences only; malformed → error with line number.
- [Which local TTS engines fit a CPU-only machine?](issues/02-local-tts-engines-cpu.md): listening-test shortlist is Kokoro-82M (best quality, voice-only Tone, needs sherpa-onnx or a 3.13 venv on Python 3.14), Kitten TTS 2 Mini (Apache, active, calm described voices, French) and Pocket TTS (Python 3.14-native, French, no Speed parameter); Pauses are always inserted by our code.
- [Provide the example Script](issues/01-provide-example-script.md): `examples/example.txt` supplied; only marker is `[pause Ns]` (38×, 3–60s); ~1,150 words + ~19 min silence ≈ 28 min Recording.

## Not yet specified

_(empty: every route decision is made, and no tickets remain open. Destination reached on 2026-12-12.)_


## Out of scope

- Background music, ambient sound, bells/chimes: output is voice only.
- Voice cloning from a sample.
- Multiple speakers in one Recording.
- Web UI (possible later effort).
- Tone control (emotion/style): Kokoro can't do it; `[tone …]` is reserved for a future engine. See [Which Tone names exist in v1?](issues/06-tone-vocabulary.md).
- Pronunciation/emphasis hints: the listening test exposed no mispronunciations (misaki handled every word of the example), so not needed for v1.
- Cloud TTS engines in v1 (the engine seam keeps the door open).
