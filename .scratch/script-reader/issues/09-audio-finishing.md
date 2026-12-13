# How is the Recording finished?

Type: grilling
Status: resolved
Blocked by: none
Mode: HITL

## Question

Decide what the assembly step does to the audio beyond joining segments and silence:
- loudness normalisation (target LUFS? per segment or whole Recording?)
- fade-in/out at the start and end, and short fades at segment seams to avoid clicks
- trimming Kokoro's own leading/trailing silence from each segment, so Pauses and Paragraph gaps are exact
- MP3 encoding settings (bitrate, mono, sample rate) and file metadata (title from the Script?)

## Answer

Resolved 2026-12-12 by grilling, using measurements of Kokoro output (af_heart, speed 0.85).

**Measured**: Kokoro pads each segment with ≈0.35–0.45s of leading and ≈0.5–0.6s of trailing near-silence (below −45 dBFS). Segment peaks are about −9 to −11 dBFS. The prototype samples measure −25 LUFS integrated with 7.5 LU LRA. So in the listening test every gap and Pause sounded ≈0.95s longer than its number.

**Decisions**
- **Trim**: trim every segment to its speech (−45 dBFS threshold), keeping ≈50ms margin each side. Pauses and Paragraph gaps are then exact, as [What is the Script format?](03-script-format.md) requires.
- **Recalibrated built-in presets**, so they sound as approved in the listening test: `somatic` paragraph_gap **2.4s** (was 1.5), `default` paragraph_gap **1.7s** (was 0.8). This amends [How are presets and settings structured?](05-presets-and-settings.md).
- **Seams**: a 10ms fade-in/out on each trimmed segment. No other fades at the start or end of the Recording.
- **Loudness**: normalise the whole assembled Recording (not per segment) to **−16 LUFS integrated, −1.5 dBTP true peak**, with ffmpeg `loudnorm` in two-pass mode.
- **Encoding**: MP3 is mono, 24 kHz, 64 kbps CBR (≈13 MB for the 28-min example). WAV is 16-bit, 24 kHz, mono.
- **Metadata**: the title tag is the Script's file base name. A comment tag records the Narrator and preset.
- Cache note: the cache stores the **untrimmed** synthesis output. Trim, fades and loudness are part of assembly, so they can be tuned later without re-synthesis.
