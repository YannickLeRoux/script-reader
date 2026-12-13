# script-reader

Turns a text **Script** into a narrated **Recording** (MP3 or WAV) with exact Pauses and adjustable Speed. It uses the Kokoro-82M voice model, which runs locally on the CPU. Vocabulary is defined in [GLOSSARY.md](GLOSSARY.md). The full spec is in [.scratch/script-reader/spec.md](.scratch/script-reader/spec.md).

## Install

Requires [uv](https://docs.astral.sh/uv/) and ffmpeg (with libmp3lame).

```bash
uv tool install --python 3.13 .
```

The first render downloads the Kokoro model (~330 MB) from Hugging Face.

## Use

```bash
script-reader check examples/example.txt               # validate, estimate length
script-reader render examples/example.txt              # -> examples/example.mp3
script-reader render examples/example.txt --section Standing           # preview -> example.preview.mp3
script-reader render examples/example.txt --lines 42 --reroll          # fresh take of one line
script-reader render examples/example.txt --narrator bf_emma --speed 0.9
script-reader voices | presets [NAME] | cache clear | guide
```

`script-reader guide` prints instructions to paste into an LLM prompt, so that it writes valid Scripts.

## Script format (short)

```text
---
preset: somatic          # optional header: preset, narrator, speed, paragraph_gap, format
---

# Section name           (never spoken)

One sentence per paragraph.

[pause 20s]              exact silence: 20s, 1.5s, 2m

[speed 0.9]              slower from here; [speed default] resets
```

Presets: `default` (af_heart, 1.0, 1.7s gaps) and `somatic` (af_heart, 0.85, 2.4s gaps). Your own presets go in `~/.config/script-reader/presets/<name>.yaml`.

## Develop

```bash
uv sync
uv run pytest
```
