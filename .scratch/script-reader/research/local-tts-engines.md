# Local TTS engines for a CPU-only machine (state as of 2026-12-12)

Research for [issue 02](../issues/02-local-tts-engines-cpu.md). Target: Linux, CPU only, Python 3.14, ffmpeg; one **Narrator** per **Recording**; slow, calm, long-form delivery with long **Pauses**; adjustable **Speed** and **Tone**; English required, French nice-to-have.

Nothing was installed or run. Repo and package metadata were pulled on 2026-12-12 from the GitHub API, the PyPI JSON API and the Hugging Face model API. Feature claims come from each project's README, docs or model card, linked per engine below. Naturalness judgements are marked as *vendor claim*, *published benchmark* or *unverified*. The listening test (issue 04) is meant to settle them.

## Key findings

1. **Silence is our job, not the engine's.** No engine here renders an arbitrary Pause precisely from inline markup. The closest are Piper's `sentence_silence`, Supertonic's `silence_duration` and Kitten's `chunk_gap_s`, and all three are uniform gaps between chunks. Pocket TTS lists "adding silence in the text input" as unsupported. So the CLI should synthesise segment by segment and insert exact silence itself (numpy/ffmpeg). This works with every engine, and it is also the unit we need for incremental re-render.
2. **Python 3.14 is a real filter.** Several packages declare an upper bound below 3.14: `kokoro` and `misaki` 0.9.4 (`<3.14` on GitHub, `<3.13` on PyPI), `kokoro-onnx` 0.6.1 (`<3.14`), and `neutts` 1.4.1 (cp310–cp313 wheels only). The packages that do declare 3.14 support are `pocket-tts` (`<3.15`, README says 3.14), `piper-tts` (abi3 wheel), `coqui-tts` (`<3.15`), `chatterbox-tts` (torch ≥2.9 marker for 3.14), `onnxruntime` 1.32 (cp314 wheels) and `sherpa-onnx` 2.0.4 (cp314 wheels). `sherpa-onnx` can run Kokoro, Piper, Kitten, Pocket TTS and Supertonic ONNX exports, so it gives us a 3.14-compatible route to Kokoro. The other route is a uv-managed Python 3.13 venv for the engine.
3. **Native Tone control on CPU is scarce.** Engines that take emotion tags or prompts (Kitten TTS 2 at 1.7B, Orpheus, Chatterbox, Parler, NeuTTS-2E) are either heavy LLM-style models or unmaintained. The small CPU-friendly models express Tone through **voice choice**: Kitten's "Gentle yoga instructor", "Soothing nurse" and "Hushed museum guide" voices, or Pocket TTS's style-specific reference clips. Speed can be set natively on Kokoro, Kitten 2 tiny models, Piper and Supertonic, but Pocket TTS has no speed parameter.
4. **Several 2025 favourites are now retired or archived:** Chatterbox (retired research since Aug 2026), Supertonic (GitHub repo archived, weights moved to `supertone-oss-archive`), the original Coqui TTS and rhasspy/piper (Piper continues as OHF-Voice/piper1-gpl).

## Comparison table

RTF = synthesis time ÷ audio duration (lower is faster; below 1 is faster than real time).

| Engine (model) | Size | CPU speed (source) | Speed control | Tone/style control | Pauses | English | French | Weights licence | Maintenance (last push / release) | Py 3.14 |
|---|---|---|---|---|---|---|---|---|---|---|
| **Kokoro-82M** | 82M; ONNX ~300 MB, ~80 MB quantised | RTF 0.64 ONNX / 0.66 PyTorch on 4-core Xeon 8272CL; best UTMOS in that test (4.44–4.46) [B1] | `speed=` native | Voice choice only (28 US/UK voices, graded A–F) | External (text split only) | Strong (af_heart A, af_bella A-) | 1 voice, `ff_siwis` B-, <11 h data | Apache-2.0 | Model frozen Apr 2025; `kokoro` repo last push Aug 2025 | ✗ in `kokoro`/`kokoro-onnx`; ✓ via `sherpa-onnx` |
| **Kitten TTS 2 Mini** (and Nano/Pico) | 82M (47–83 MB ONNX) | "Faster than realtime on a single smartphone CPU thread" (Pico, vendor) [K1]; no x86 RTF published | `speed=` native | Voice choice: 118 described voices (e.g. Serena "gentle yoga instructor", Iris "hushed museum guide"); no emotion tags on tiny models | External; chunk joins use 0.15 s silence | Yes, many voices | 7 voices (Camille, Chloe, Manon, Louis, Antoine, Julien, Mathis); CER 2.1% (nano) [K2] | Apache-2.0 | Very active (pushed 2026-12-11; models Nov 2026) | Likely ✓ (`kittenml` 0.9.9 has no upper bound; pulls torch) |
| **Kitten TTS 2** (1.7B ternary) | 0.5–1 GB | "Realtime on CPUs", ~6 GB RAM (vendor) [K1] | ✗ (sampling presets only) | **Native**: `[tender]`, `[contemplative]`, `[sad]`… plus `<sigh>`, `<pause>`, `(((emphasis)))`, marked beta | `<pause>` event (not timed) + external | 115 voices | 1 French reference voice, "more fragile" | Stellon Labs Community (free under US$1M revenue/funding; attribution) | Active | Likely ✓ (`kitten_tts_cpp` has cp314 wheels) |
| **Pocket TTS** (Kyutai) | 100M (English down to 1.9M) | ~6× real time on M4 with 2 cores (vendor); RTF 0.71 on 4-core Xeon [B1]; UTMOS 4.10 [B1] | ✗ (none in API) | Voice/reference clip (catalogue incl. Expresso style clips); `temp` | **Explicitly unsupported**: external | ~25 catalogue voices | Yes (`estelle` voice; 24-layer French variant) | CC-BY-4.0 (gated; per-voice licences) | Very active (v4.0.1 Oct 2026, pushed Dec 2026) | ✓ declared |
| **Piper** (OHF-Voice/piper1-gpl) | 5–75 MB per voice (VITS) | Very fast; built for Raspberry Pi-class hardware; no fresh x86 RTF published | `length_scale` 0.5–2.0 | Voice choice; `noise_scale`, `noise_w_scale` | `sentence_silence` (uniform); external | Many voices | Several fr_FR voices (some lack nasal vowels) | Engine GPL-3.0; voice licences vary per dataset | Active (v1.9.1 on 2026-12-11), seeking maintainers | ✓ (abi3 wheel) |
| **Supertonic 3** | small ONNX | RTF 0.12 (2-step) / 0.24 (5-step), UTMOS 1.53 / 4.32 on 4-core Xeon [B1] | `speed` 0.7–2.0 | 10 preset voices; `<breath>`, `<sigh>`, `<laugh>` | `silence_duration` between chunks; external | Yes | Yes (31 languages) | OpenRAIL-M | **Archived** (no fixes) | ✓ (`supertonic` + onnxruntime) |
| **XTTS-v2** (idiap `coqui-tts`) | ~2 GB, autoregressive | Slow on CPU; no official CPU RTF | `speed=` | Reference clip / built-in speakers | External | Yes | Yes (17 languages) | **Coqui Public Model Licence (non-commercial)** | Fork active (0.28.0 Oct 2026); weights frozen 2023, Coqui Inc. defunct | ✓ (`<3.15`) |
| **F5-TTS** | ~335M flow-matching | GPU-oriented; CPU slow (multi-step sampling) | `speed=` | Reference clip only (cloning) | External | Yes | Community fine-tunes only | **CC-BY-NC-4.0** | Active (1.2.0 Nov 2026) | No bound declared; heavy deps (gradio, bitsandbytes) |
| **Chatterbox** (Resemble) | 110M Nano / 350M Turbo / 500M Multilingual V3 | Nano "3× realtime on 8 CPU cores" (vendor, English only) | ✗ | `exaggeration`/`cfg_weight` (original); paralinguistic tags (Turbo/Nano) | External | Yes | Multilingual V3 (23 languages) | MIT; Perth watermark | **Retired Aug 2026** | ✓ marker for 3.14 |
| **NeuTTS** (Air/Nano/2E) | 0.5B / ~0.2B, GGUF | 119–221 tok/s on Ryzen 9 HX 370 (vendor, llama-bench) | ✗ | 2E: 7 emotions, 4 fixed speakers (English) | External | Yes | NeuTTS-Nano-French | Air/Nano: NeuTTS Open Licence; 2E: Apache-2.0; watermarked | Active (models Nov 2026) | ✗ (`neutts` wheels cp310–313) |
| **Parler-TTS** | 880M mini / 2.3B large | Slow on CPU | Via text description | **Native via description** ("calm, slow, close-mic…") | External | Yes | No (English only in official models) | Apache-2.0 | Stale (last push Dec 2024) | ✗ in practice (pins `transformers==4.46.1`) |
| **Orpheus** | 3B Llama | Not CPU-viable (vLLM) | ✗ | Tags `<sigh>`, `<laugh>`… | External | Yes | Separate research models | Apache-2.0 | Stale (last push Dec 2025; pip 0.1.0 Mar 2025) | ✗ (vLLM) |
| **StyleTTS2** | ~100M | Fast-ish | `alpha/beta`, speed via duration | Reference style | External | Yes | No | MIT (code) | Stale (Aug 2024); superseded by Kokoro | ✗ in practice (old pins) |
| **VibeVoice-Realtime-0.5B** (Microsoft) | 0.5B | GPU-oriented; no CPU figures | ✗ | Voice prompt | External | Yes | Experimental speakers | MIT | Active repo (Oct 2026), focus has moved to ASR | Unverified |

[B1] is a third-party reproducible benchmark (one machine, UTMOS rather than human ratings), so read it as an indication. [K1]/[K2] are KittenML's own claims and measurements.

## Notes per engine

### Kokoro-82M
- Apache-2.0 open-weight StyleTTS2-derived model. 24 kHz. The API takes `speed=` and `split_pattern`. Source: [hexgrad/kokoro README](https://github.com/hexgrad/kokoro), [model card](https://huggingface.co/hexgrad/Kokoro-82M).
- Voices are graded by training data quality and quantity. `af_heart` (A) and `af_bella` (A-) are the best; many male voices are graded D. **French has a single voice, `ff_siwis` (B-, <11 h data)**, and the card says non-English support "may be absent or thin". The card also warns of *rushing* on utterances over 400 tokens and *weakness* under 10–20 tokens, so segments need to be sized sensibly. Source: [VOICES.md](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md).
- Speed: [B1] measured RTF ~0.64–0.66 on a 4-core Xeon with the top UTMOS of all models tested. `kokoro-onnx` gives the model as ~300 MB (~80 MB quantised). Source: [kokoro-onnx README](https://github.com/thewh1teagle/kokoro-onnx).
- Maintenance and Python: the model has not changed since April 2025 and the `kokoro` repo was last pushed in August 2025. `kokoro` and `misaki` declare `<3.14`, as does `kokoro-onnx` 0.6.1, so none installs on 3.14. Workarounds are [`sherpa-onnx`](https://github.com/k2-fsa/sherpa-onnx), which ships cp314 wheels (2.0.4) and a `kokoro-multi-lang-v1_0` export, or a uv-managed Python 3.13 environment. Needs espeak-ng for out-of-vocabulary words and French.
- Tone: voice choice only. There is no emotion control.

### Kitten TTS 2: Mini / Nano / Pico (small ONNX models)
- Apache-2.0 models and voice packs. Released Nov 2026. Runs on ONNX Runtime with int8 or int4 weights. The API takes `speed=`. Mini covers 16 languages with 118 voices, including 7 French voices (4 male, 3 female). Sources: [kitten-tts-2-mini card](https://huggingface.co/KittenML/kitten-tts-2-mini), [docs/kitten-tts-2-tiny.md](https://github.com/KittenML/KittenTTS/blob/main/docs/kitten-tts-2-tiny.md).
- English voices carry character descriptions that line up well with our use case: Serena "gentle yoga instructor", Iris "hushed museum guide", Eleanor "somber historian". This gives Tone-through-voice. The tiny models have no emotion tags.
- Quality evidence comes from the vendor only: Whisper CER on held-out sentences is fr 1.94–2.13% and en ~1.1% (nano/pico). Speed: Pico is "faster than realtime on a single smartphone CPU thread, 40–50 MB peak memory". No published x86 RTF or naturalness benchmark exists for Mini yet. Source: [KittenTTS README](https://github.com/KittenML/KittenTTS).
- Long text is split at sentence ends (≤350 phonemes) and joined with 0.15 s silence.
- Install: `pip install kittenml` (0.9.9, 2026-12-01, `requires_python >=3.10`). It hard-depends on torch, librosa and diffusers even for ONNX use. There is no declared 3.14 blocker, but this is unverified. The repo is very active (pushed 2026-12-11).

### Kitten TTS 2 (1.7B ternary speech LM)
- The only CPU-targeted model with **native emotion tags** that suit calm delivery (`[tender]`, `[contemplative]`, `[sad]`, `[mundane]`), plus `<sigh>`, `<pause>` and `(((emphasis)))`. KittenML labels emotion control "early beta: steers delivery rather than guaranteeing it". It has 115 voices, including Serena and Grace. Sources: [voices-and-expression.md](https://github.com/KittenML/KittenTTS/blob/main/docs/voices-and-expression.md), [model card](https://huggingface.co/KittenML/kitten-tts-2).
- CPU use: "about 6 GB of RAM". Fastest through the llama.cpp fork [`kitten_tts_cpp`](https://github.com/KittenML/kitten-tts-2-cpp) (cp314 wheels, beta). It has **no speed parameter**, only `stable`/`expressive` sampling presets. Sampled output is not deterministic across runtimes, which matters for incremental re-render: re-synthesised segments may sound different.
- Licence: [Stellon Labs Community Licence](https://huggingface.co/KittenML/kitten-tts-2/blob/main/LICENSE.md). It is free for research, non-commercial use and commercial use under US$1M revenue or funding, with attribution and registration for commercial use. Non-English voices rest on one reference clip each and are "more fragile".

### Pocket TTS (Kyutai)
- 100M-parameter CPU-first model with English models down to 1.9M. Kyutai claims ~6× real time on an M4 using 2 cores and ~200 ms first-chunk latency. [B1] measured RTF ~0.71 on a 4-core Xeon, and the README reports ~2.3–2.5× real time on a 4-vCPU cloud VM. Supports English, French, German, Portuguese, Italian, Spanish and Dutch, with larger 24-layer variants for the non-English languages. The README says it "can handle infinitely long text inputs". Source: [pocket-tts README](https://github.com/kyutai-labs/pocket-tts), [model card](https://huggingface.co/kyutai/pocket-tts).
- Tone comes from the voice prompt: any reference clip, or the catalogue in [kyutai/tts-voices](https://huggingface.co/kyutai/tts-voices), which includes Expresso style recordings. Using a catalogue voice is not voice cloning in our sense, but it is the same mechanism. `temp` sets sampling temperature (default 0.3). **No speed parameter** in [the Python API](https://github.com/kyutai-labs/pocket-tts/tree/main/docs). Speed would need a slow-speaking reference clip or ffmpeg `atempo` post-processing. **Silence in text input is listed as unsupported** ([issue #6](https://github.com/kyutai-labs/pocket-tts/issues/6)).
- Licence CC-BY-4.0 (gated on HF). Each voice has its own licence, listed on the tts-voices page. `pocket-tts` 4.0.1 (Oct 2026) explicitly supports Python 3.10–3.14. Install with the CPU torch index (`--extra-index-url https://download.pytorch.org/whl/cpu`) to avoid CUDA wheels. Standalone Rust binaries are also published.

### Piper (OHF-Voice/piper1-gpl)
- The successor to rhasspy/piper, which is now archived. v1.9.1 was released 2026-12-11. The Open Home Foundation is "looking for maintainers". Engine licence is GPL-3.0. Voice licences come from each voice's dataset (see MODEL_CARD), and the project makes no grant of its own. Sources: [README](https://github.com/OHF-Voice/piper1-gpl), [LICENSING.md](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md).
- Controls: `length_scale` (0.5–2.0, above 1 is slower), `noise_scale`, `noise_w_scale` and `sentence_silence`. Source: [API_PYTHON.md](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/API_PYTHON.md).
- French voices exist. Older `fr_FR-siwis-low`, `gilles-low` and `mls_1840-low` drop nasal vowels. Source: [VOICES.md](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/VOICES.md).
- The fastest and most dependable option (abi3 wheel, onnxruntime only), but VITS-era prosody is generally less natural than the 2025–26 models (unverified, so let the listening test decide). Good as a baseline or fallback.

### Supertonic 3
- Fastest in [B1] (RTF 0.12–0.24) with UTMOS 4.32 at 5 steps. Covers 31 languages including French. API takes `speed` 0.7–2.0, `total_steps` and `silence_duration`, plus `<breath>` and `<sigh>` tags. Has 10 preset voices. Sources: [supertonic-3 card](https://huggingface.co/supertone-oss-archive/supertonic-3), [supertonic-py](https://github.com/supertone-oss-archive/supertonic-py).
- **The repo is archived: "no updates, bug fixes, security patches, or support".** Weights are OpenRAIL-M (use-based restrictions; commercial use allowed). Frozen ONNX weights plus onnxruntime are low-risk to keep using, so it is a reasonable reserve.

### XTTS-v2 (Coqui, via idiap `coqui-tts`)
- The idiap fork is maintained (0.28.0, Oct 2026, Python `<3.15`), but the XTTS-v2 weights date from 2023 and use the non-commercial **Coqui Public Model Licence**. Coqui Inc. no longer exists to sell a commercial licence. Covers 17 languages including French. Speed is adjustable. The autoregressive GPT backbone is slow on CPU. Sources: [idiap/coqui-ai-TTS](https://github.com/idiap/coqui-ai-TTS), [coqui/XTTS-v2](https://huggingface.co/coqui/XTTS-v2).

### F5-TTS
- Actively maintained (1.2.0, Nov 2026). The code is MIT but **pre-trained weights are CC-BY-NC-4.0** (Emilia data). It needs a reference clip (zero-shot cloning) and is GPU-oriented. Source: [SWivid/F5-TTS](https://github.com/SWivid/F5-TTS).

### Chatterbox (Resemble AI)
- **"As of August 2026, Chatterbox is retired research and is no longer maintained."** Code and weights are MIT, and outputs carry a Perth watermark. Nano (110M, English) claims 3× real time on 8 CPU cores. Multilingual V3 (500M) covers French. The original model exposes `exaggeration`/`cfg_weight` for intensity. Source: [resemble-ai/chatterbox](https://github.com/resemble-ai/chatterbox).

### NeuTTS (Neuphonic)
- NeuTTS-2E (Apache-2.0, English, 4 fixed speakers) has emotions angry, disgusted, fearful, happy, neutral, sad and surprised, but no "calm" or "tender". A French Nano model exists under the NeuTTS Open Licence. Runs as GGUF via llama-cpp-python, which must be compiled for good CPU speed. Outputs are watermarked. `neutts` ships wheels only up to cp313. Source: [neuphonic/neutts-air](https://github.com/neuphonic/neutts-air).

### Parler-TTS, Orpheus, StyleTTS2, VibeVoice
- **Parler-TTS**: steering by natural-language description would map nicely onto Tone, but the repo has been dormant since Dec 2024, pins `transformers==4.46.1` and is English-only. ([repo](https://github.com/huggingface/parler-tts))
- **Orpheus**: a 3B model that needs vLLM and a GPU. Last pushed Dec 2025. ([repo](https://github.com/canopyai/Orpheus-TTS))
- **StyleTTS2**: dormant since Aug 2024. Kokoro is its practical successor. ([repo](https://github.com/yl4579/StyleTTS2))
- **VibeVoice-Realtime-0.5B**: MIT, English-first, GPU-oriented, with no CPU figures published. ([repo](https://github.com/microsoft/VibeVoice))

## Shortlist for the listening test (issue 04)

1. **Kokoro-82M**, run through `sherpa-onnx` on 3.14 or `kokoro-onnx` in a 3.13 venv. It is the quality benchmark: highest UTMOS in [B1], RTF ~0.65 on a 4-core CPU, native `speed`, and Apache. Weaknesses: no Tone control beyond voice choice, one mediocre French voice, and a frozen upstream.
2. **Kitten TTS 2 Mini** (ONNX int8). Newest and actively maintained. Apache. Native `speed`. Tone through purpose-described calm voices (Serena, Iris). Good French coverage (7 voices) in one model. It has no independent naturalness data yet, which is exactly what the test should measure. If its prosody falls short, try the **1.7B Kitten TTS 2** in the same session to judge whether `[tender]`/`[contemplative]` tags justify its ~6 GB RAM, lack of a speed parameter and Stellon licence.
3. **Pocket TTS**. Officially supports Python 3.14, CPU-first, CC-BY-4.0, French included, handles long text, and very active. Tone through reference voice. The things to check are its lack of native Speed (does `atempo` or a slow reference clip sound acceptable for slow, calm delivery?) and its RTF on this machine.

Reserves: **Piper** as a fast, deterministic baseline, and **Supertonic 3** if speed matters more than maintenance. Excluded for v1: XTTS-v2 and F5-TTS (non-commercial weights, slow on CPU), Chatterbox (retired), Orpheus, Parler and StyleTTS2 (GPU-bound or stale).

**What the test should measure for each candidate:** the same ~2-minute somatic Script excerpt in English (plus French where supported), at Speed 1.0 and about 0.85; wall-clock RTF and peak RSS on this machine; how segment seams sound once our own silence is inserted; and whether re-synthesising one segment changes its sound (determinism for incremental re-render).

## Sources

- [B1] gauravvij, "Kokoro vs Supertonic 3 TTS" CPU benchmark (2026-07-06; Xeon Platinum 8272CL, 4 cores, Python 3.12, UTMOS): https://github.com/gauravvij/kokoro-tts-vs-supertonic-3-tts/blob/main/results/benchmark_report.md
- [K1] KittenML README: https://github.com/KittenML/KittenTTS
- [K2] Kitten TTS 2 tiny-models doc (CER table): https://github.com/KittenML/KittenTTS/blob/main/docs/kitten-tts-2-tiny.md
- Project repos, model cards and docs are linked inline in each note. Repo status, licence and release dates come from the GitHub API (`repos/{owner}/{repo}`, `/releases/latest`). Python bounds come from the PyPI JSON API (`requires_python`, wheel tags). All were queried on 2026-12-12.
