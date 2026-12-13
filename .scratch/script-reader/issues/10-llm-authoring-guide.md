# What goes in the LLM authoring guide?

Type: grilling
Status: resolved
Blocked by: none
Mode: HITL

## Question

Scripts are written by an LLM, so the tool needs a guide that makes the LLM produce valid Scripts. Decide:
- its contents: the format rules from [What is the Script format?](03-script-format.md) (minus Tone, per [Which Tone names exist in v1?](06-tone-vocabulary.md)), header keys from [How are presets and settings structured?](05-presets-and-settings.md), plus writing advice for TTS (sentence length, spelling out numbers, avoiding abbreviations)
- its form: a prompt snippet to paste, a Markdown doc shipped with the tool, a CLI command that prints it, or all of these
- whether it includes the example Script as a worked example

## Answer

Resolved 2026-12-12 by grilling.

- **Form**: one Markdown file shipped inside the package and printed by a new **`script-reader guide`** command (pipe it or copy it into an LLM prompt). This amends [What commands does the CLI offer?](08-cli-surface.md).
- **Voice**: written *to the LLM* as prompt instructions. It covers only format and spoken-delivery rules. The user supplies the content brief (topic, length, style) in their own prompt.
- **Contents** (nothing more):
  - **Format**: paragraphs separated by blank lines; `#` headings are unspoken Sections; `[pause 20s|1.5s|2m]` is exact silence, and Paragraph gaps already exist, so no short pauses between ordinary lines; `[speed 0.9]` / `[speed default]` only between sentences; optional YAML header with `preset`, `narrator`, `speed`, `paragraph_gap`, `format`; no Tone ([Which Tone names exist in v1?](06-tone-vocabulary.md)); no other square brackets.
  - **Writing for speech**: one sentence per paragraph for calm pacing; spell out numbers, units and abbreviations; no symbols, emoji, parentheses or stage directions in the prose (use Markers instead).
  - **Output discipline**: return only the Script, with no commentary and no code fences.
- **Worked example**: a short (~15-line) excerpt derived from `examples/example.txt`, showing a header, a Section heading, Pauses and one Speed change. Not the full Script.
- **Scope**: general-purpose only. No use-case-specific advice (e.g. somatic pause lengths). That belongs in the user's own prompts.
