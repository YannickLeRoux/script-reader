# How does the render cache work?

Type: grilling
Status: resolved
Blocked by: 04
Mode: HITL

## Question

Kokoro output is not repeatable (see [Which Kokoro voices and Speed sound right?](04-engine-listening-test.md)), so incremental re-render must reuse cached audio. Each paragraph is one synthesis segment. Decide:
- what a segment's cache key contains (text, Narrator, Speed, engine + model version, …)
- where the cache lives (next to the Script, in a user cache dir, …) and how it gets cleaned up
- how to force re-synthesis of one segment you didn't like even though its text is unchanged (e.g. a "re-roll" by Section or line)
- whether the silence and assembly step always re-runs (cheap) while only synthesis is cached

## Answer

Resolved 2026-12-12 by grilling.

- **Unit**: one paragraph is one synthesis segment. Only synthesis is cached. **Assembly** (Paragraph gaps, Pauses, joining, encoding to mp3/wav) re-runs from the cache on every render.
- **Cache key**: a hash of the segment text (whitespace normalised) + Narrator + effective Speed (base × inline multiplier) + engine name + model version + `kokoro` package version. Paragraph gaps, Pauses and the segment's position are *not* in the key, so changing them never triggers re-synthesis.
- **Location**: one shared, content-addressed cache at `~/.cache/script-reader/`. The same sentence in two Scripts is synthesised once.
- **Storage**: 16-bit, 24 kHz mono WAV per segment (≈26 MB for the example's ~9 min of speech). There is **no automatic eviction** in v1, only a manual clear. How that clear appears on the CLI belongs to [What commands does the CLI offer?](08-cli-surface.md).
- **Re-roll**: forces fresh synthesis of unchanged text, selected by line number or line range in the Script, or by Section. The new version replaces the cached one, and no history is kept. Because the cache is shared, other Scripts with the same text pick up the re-rolled version the next time they are rendered. Recordings already made don't change.
- **Crash safety and resume**: each segment is written to the cache as soon as it is synthesised, atomically (temp file + rename). An interrupted render resumes where it stopped when run again. This settles the "resuming after a crash" fog.
