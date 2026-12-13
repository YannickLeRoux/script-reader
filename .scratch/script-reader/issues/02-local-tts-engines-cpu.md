# Which local TTS engines fit a CPU-only machine?

Type: research
Status: resolved
Blocked by: none
Mode: AFK

## Question

Survey current local/open TTS engines (e.g. Kokoro, Piper, XTTS-v2, F5-TTS, Chatterbox, StyleTTS2, Parler-TTS, Orpheus, and anything newer as of late 2026). For each, report:
- naturalness for slow, calm, long-form narration
- CPU-only synthesis speed (real-time factor), RAM footprint
- control over Speed, and over Tone/emotion/style (native, via voice choice, via prompt, or none)
- whether it can render silence precisely or needs external Pauses
- English voices available; French support and quality
- licence (commercial use OK?), maintenance status, Python 3.14 / pip install story

End with a shortlist of 2–3 candidates for a listening test.

## Answer

Full findings: [research/local-tts-engines.md](../research/local-tts-engines.md) (comparison table, a sourced note per engine, shortlist).

**Shortlist for the listening test:**
1. **Kokoro-82M.** Quality benchmark: best UTMOS and RTF ~0.65 on a 4-core CPU in a published benchmark. Native `speed`, Apache-2.0. Tone through voice choice only. One weak French voice. Upstream frozen since 2025. `kokoro`/`kokoro-onnx` declare `<3.14`, so run it via `sherpa-onnx` (cp314 wheels) or a 3.13 venv.
2. **Kitten TTS 2 Mini.** 82M ONNX, Apache-2.0, very active (Nov 2026 models). Native `speed`. Tone through calm, described voices (e.g. Serena "gentle yoga instructor"). 7 French voices. Only vendor quality data exists. The 1.7B Kitten TTS 2 is the stretch option for native emotion tags (`[tender]`, `[contemplative]`): ~6 GB RAM, no speed control, Stellon licence.
3. **Pocket TTS (Kyutai).** 100M, CPU-first, CC-BY-4.0, officially supports Python 3.14, includes French, very active. Tone through the reference voice. No Speed parameter and no in-text silence.

**Key facts:** no engine renders precise Pauses, so the CLI should insert silence itself between synthesised segments, which also fits incremental re-render. Reserves are Piper (fast baseline, GPL engine) and Supertonic 3 (fastest, but archived). Excluded: XTTS-v2 and F5-TTS (non-commercial weights), Chatterbox (retired Aug 2026), Orpheus, Parler and StyleTTS2 (GPU-bound or stale).
