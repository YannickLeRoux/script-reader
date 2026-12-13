# What is the Script format?

Type: grilling
Status: resolved
Blocked by: 01
Mode: HITL

## Question

Using the example Script, define the format an LLM should produce:
- how a Pause is marked (fixed durations? named lengths like "short/long"?)
- how inline Tone and Speed changes are marked, and how long they last
- the header (Narrator, preset, defaults): its syntax and fields
- what happens to malformed or unknown markers (error, warning, or read aloud?)
- what text is never spoken (headings, stage directions, comments)

## Answer

Resolved 2026-12-12 by grilling. The existing example Script is already valid under these rules.

**Structure**
- Plain UTF-8 text. Paragraphs are separated by blank lines. Sentences within a paragraph flow at the normal speaking rhythm.
- Each paragraph break inserts a **paragraph gap**. Its length comes from the preset/settings, and a Pause marker overrides it.
- Markdown headings (`#`, `##`, …) are **Section** labels. They are never spoken, and they are used for previewing one Section and for incremental re-render.
- An optional YAML **header** can go at the very top, between `---` lines. It holds Script-level settings (e.g. `preset`, `narrator`, `speed`, `tone`, `language`). The field list and how it ranks against presets and CLI flags belong to [How are presets and settings structured?](05-presets-and-settings.md). Scripts without a header are valid.
- No other comment syntax.

**Markers**: lowercase, in square brackets, on their own line or inline between sentences (never mid-sentence: that is an error).
- `[pause <duration>]`: `<duration>` is seconds with optional decimals (`20s`, `1.5s`) or minutes (`2m`). No named lengths.
  - It gives **exactly** that much silence. It *replaces* the paragraph or sentence gap at that point and doesn't add to it.
  - Inline is allowed: `Stay there. [pause 3s] And now, stop.`
  - Pauses next to each other add up (`[pause 20s]` + `[pause 10s]` = 30s).
  - A Pause at the very start or end gives leading or trailing silence.
- `[speed <multiplier>]`: relative to the Narrator's base Speed (`1.0` = base, `0.85` = slower). It stays in effect until the next `[speed …]`. `[speed default]` resets it.
- `[tone <name>]`: stays in effect until the next `[tone …]`. `[tone default]` resets it. Only the syntax is fixed here. Which names are valid is decided by [Which Tone names exist in v1?](06-tone-vocabulary.md).

**Errors**: a malformed marker, an unknown marker or Tone name, or a mid-sentence Tone/Speed marker stops the render with an error that gives the line number. Markers are never read aloud.

**Not in v1**: pronunciation or emphasis hints (noted as fog on the map).
