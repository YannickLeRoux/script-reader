# Which Tone names exist in v1?

Type: grilling
Status: resolved
Blocked by: 04
Mode: HITL

## Question

Kokoro has no emotion or style control. Its only levers are **voice choice** and **Speed**. Given that, decide what `[tone <name>]` means in v1:
- (a) each Tone name maps to a different Kokoro voice. This breaks "one Narrator per Recording" unless sibling voices count as the same Narrator.
- (b) each Tone name maps to a Speed adjustment and/or a default Paragraph gap. This is "pacing presets" rather than true Tone.
- (c) drop `[tone …]` from v1. The marker stays reserved and raises an error until an engine with real Tone control is added.

Also decide what `default` means, and whether Tone names are defined in presets. Use what the listening test showed.

## Answer

Resolved 2026-12-12 by grilling. **Option (c): v1 has no Tone.**
- Kokoro's only levers are voice choice and Speed. Mapping Tone to a voice (a) would break "one Narrator per Recording". Mapping it to pacing (b) would just duplicate `[speed …]` and the Paragraph gap. Neither is Tone.
- `[tone …]` stays a **reserved** marker in the Script format. In v1 any `[tone …]` stops the render with an error that gives the line number: "Tone is not supported by the Kokoro engine".
- The LLM authoring guide must not mention Tone.
- Tone control moves to **Out of scope** for this effort. It comes back once an engine with real emotion or style control is added behind the engine seam. The `Tone` term stays in `GLOSSARY.md`, marked as not in v1.
