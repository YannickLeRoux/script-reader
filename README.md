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

## Browser UI

```bash
script-reader ui                 # opens http://127.0.0.1:8765 in your browser
script-reader ui --port 9000 --no-browser
```

A local page for writing and rendering Scripts: an editor that highlights Sections and Markers and flags mistakes as you type, a settings panel (preset, voice with a ▶ sample, Speed, Paragraph gap, format), Preview of one Section or the selected lines, and Generate with progress, Cancel and Download. It works as a scratch pad (your text is kept between visits) or on a file you Open and Save; generating with a file open writes the Recording next to it, as the command line does. Settings changed in the panel apply to renders and win over the Script's header, but are not written into the text.

The built page ships inside the package. To change the UI you need Node:

```bash
cd web && npm install
npm run dev      # hot-reloading dev server; run `script-reader ui` alongside for the API
npm test         # unit tests
npm run build    # rebuilds src/script_reader/ui_static/ — commit the result
```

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

Presets: `default` (af_heart, 1.0, 1.7s gaps) and `somatic` (af_heart, 1.0, 3s gaps: calm comes from the gaps, because slowing the voice flattens the fall at the end of sentences). Your own presets go in `~/.config/script-reader/presets/<name>.yaml`.

## Develop

```bash
uv sync
uv run pytest
```
