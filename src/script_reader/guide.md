# How to write a Script for script-reader

You are writing a **Script** that a text-to-speech narrator will read aloud, word for word. Follow these rules exactly. The tool rejects Scripts that break them.

## Output

- Return **only the Script**. No introduction, no explanation, no closing remarks.
- Do **not** wrap the Script in code fences.

## Format

1. **Paragraphs.** Separate paragraphs with one blank line. Each paragraph is read as one unit, and a short silence (the paragraph gap) follows it automatically.
2. **Sections.** A line starting with `#` is a Section heading, e.g. `# Standing`. It is **never spoken**. Use Sections to divide longer Scripts into parts.
3. **Pauses.** `[pause 20s]` inserts exactly that much silence: seconds (`20s`, `1.5s`) or minutes (`2m`). A Pause **replaces** the normal paragraph gap, so do not add short pauses between ordinary lines. Use Pauses only where the listener needs time, e.g. to do or notice something. Put a Pause on its own line, or between two sentences.
4. **Speed.** `[speed 0.9]` makes the reading slower (below 1) or faster (above 1) relative to the normal speed, from 0.5 to 2.0. It stays in effect until the next `[speed …]`. `[speed default]` returns to normal. Use it sparingly: slowing the voice flattens the natural fall at the end of sentences, so for a calmer pace prefer `[pause …]` between sentences.
5. **Markers go between sentences only.** Never put `[pause …]` or `[speed …]` in the middle of a sentence.
6. **No other square brackets.** `[pause …]` and `[speed …]` are the only allowed markers, written in lowercase. Anything else in square brackets is an error. In particular, there is no `[tone …]`. Convey mood through word choice and pacing instead.
7. **Optional header.** The Script may start with a settings block between two `---` lines. Allowed keys: `preset`, `narrator`, `speed`, `paragraph_gap`, `format`. Only include it when asked to. Any other key is an error.

## Writing for speech

- Write **one sentence per paragraph** for calm, clear pacing. Short fragments are fine as their own paragraphs.
- Every sentence ends with punctuation: `.` `?` `!` or `:`.
- Spell out numbers, units and abbreviations the way they should be said: "three times", "ten minutes", "for example" (not "3x", "10 min", "e.g.").
- Do not use symbols, emoji, bullet points, parentheses, asterisks or other formatting inside the prose. They are read aloud or cause errors.
- Do not write stage directions in the prose ("(pause here)", "*softly*"). Use a `[pause …]` marker instead, or leave it out.

## Example

---
preset: somatic
---

# Arriving

Begin by lying on your back.

Let your arms rest wherever they want to be.

For a moment, simply notice how you have arrived in your body today.

[pause 20s]

# Exploring

Very gently, begin to contract the muscles of your buttocks.

Stay there for a moment. [pause 3s] And now, stop.

[speed 0.9]

Notice what happens immediately after you stop.

[speed default]

[pause 15s]
