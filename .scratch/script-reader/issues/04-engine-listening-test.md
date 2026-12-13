# Which Kokoro voices and Speed sound right? (listening test)

Type: prototype
Status: resolved
Blocked by: 01, 02
Mode: HITL

## Decided before work began

On 2026-12-12 the user chose **Kokoro-82M** as the v1 engine, without a cross-engine listening test. The other shortlisted engines (Kitten TTS 2 Mini, Pocket TTS) stay as candidates behind the engine seam, e.g. for French.

## Question

Render the same ~1–2 minute passage of the example Script with Kokoro, including a Pause, a few paragraph gaps and short fragments like "Curves. / Circles.". Use 3–4 of the best-graded English voices (e.g. `af_heart`, `af_bella`, plus a male voice) at Speed 1.0 and about 0.85. The user listens and picks the default Narrator and base Speed. Link the audio files as assets.

While doing it, also establish and record:
- how Kokoro runs on this machine's Python 3.14: via `sherpa-onnx` (cp314 wheels), or via `kokoro`/`kokoro-onnx` in a uv-managed Python 3.13 venv. Pick the route that works and say why.
- wall-clock real-time factor and peak RAM on this machine
- how segment seams sound with our own silence inserted, and how short one-word segments sound (the model card warns about segments under 10–20 tokens)
- whether re-synthesising the same segment gives identical audio (this matters for incremental re-render)

## Answer

Resolved 2026-12-12 by prototype and the user's listening verdict.

**Assets** (throwaway, not committed; they live in the working tree only):
- Prototype script: [`prototype-kokoro/render_samples.py`](../prototype-kokoro/render_samples.py)
- Listening page and samples: [`prototype-kokoro/out/listen.html`](../prototype-kokoro/out/listen.html), plus metrics in `out/results.json`

**Verdict (user)**
- Default Narrator: **`af_heart`**.
- Base Speed for the somatic preset: **0.85**. Speed lives in the preset, not as an engine default.
- Short fragments ("Curves. / Circles. / Spirals.") stay as **separate paragraphs**: one paragraph, one synthesis segment.
- Paragraph gap default: **1.5s** (preset value).
- French: **`ff_siwis` is acceptable for v1**. No second engine is needed for French.

**Facts established on this machine** (i7-1265U, 12 threads, 30 GB RAM, CPU only)
- **Runtime route: the official `kokoro` package (0.9.4, misaki G2P) in a uv-managed Python 3.13 venv.** The sherpa-onnx route (2.0.4, installs on Python 3.14) was **rejected**: with its lexicon it *silently skips* out-of-vocabulary words. 8 of the 368 distinct words in the example are affected (arrived, arrives, becomes, interests, movements, participates, responds, Spirals), and its espeak fallback could not be enabled. misaki pronounced all of them.
- The `kokoro` package needs the spaCy model `en_core_web_sm` installed explicitly: its runtime auto-install fails inside uv venvs. Model weights download from Hugging Face (`hexgrad/Kokoro-82M`) on first use. uv was installed at `~/.local/bin/uv`.
- Speed: synthesis runs at about 0.35× real time (≈11–14s for ≈32s of speech). A ~28 min Recording (≈9 min of speech) should take about 3–4 min. Peak RAM is ≈2.9 GB (torch).
- **Not repeatable:** re-synthesising the same text gives the same length but different samples (max diff ≈0.07). Incremental re-render must therefore **cache audio**, and must never rely on re-generation matching.
- Kokoro's `speed` behaves as expected. 0.85 lengthens speech by about 10–15%.
