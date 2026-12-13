# How are presets and settings structured?

Type: grilling
Status: resolved
Blocked by: 03
Mode: HITL

## Question

Define how presets work: where preset files live, their format, which settings they can hold (Narrator, Speed, Tone, default Pause lengths, output format), and the exact precedence between preset, Script header, inline markers and CLI flags. Settle whether a Script can name its own preset.

## Answer

Resolved 2026-12-12 by grilling.

**Settings**: these keys are the same in a preset, the Script header and on the CLI. Any unknown key is an error.

| Key | Meaning | CLI flag |
|---|---|---|
| `narrator` | Kokoro voice id (e.g. `af_heart`) | `--narrator` |
| `speed` | base Speed (absolute, `1.0` = engine normal) | `--speed` |
| `paragraph_gap` | seconds of silence between paragraphs | `--paragraph-gap` |
| `format` | `mp3` or `wav` | `--format` |

The header and CLI also accept `preset` (`--preset`). There is **no `language` setting**: language comes from the Narrator's id prefix (`a*` US English, `b*` UK English, `f*` French). This overrides the `language` example listed in [What is the Script format?](03-script-format.md). Tone definitions are not part of presets until [Which Tone names exist in v1?](06-tone-vocabulary.md) says otherwise. There is no `engine` key in v1, since Kokoro is implied.

**Presets**
- YAML, one file per preset, `<name>.yaml`. No inheritance (`extends`) in v1.
- Built-in presets ship with the tool. User presets live in `~/.config/script-reader/presets/`, and a user preset with the same name overrides the built-in one. There are no per-project preset folders in v1.
- Built-ins:
  - `default`: `af_heart`, speed 1.0, paragraph_gap 0.8, mp3 (0.8s is untested and tunable)
  - `somatic`: `af_heart`, speed 0.85, paragraph_gap 1.5, mp3

**Which preset applies**: `--preset` on the CLI, else `preset:` in the header, else `default`.

**Precedence for base values**: built-in defaults < chosen preset < Script header < CLI flags. Inline `[speed x]` markers multiply the resolved base Speed until the next change. `[speed default]` returns to the base Speed.

## Comments

- 2026-12-12: The built-in paragraph_gap values were recalibrated by [How is the Recording finished?](09-audio-finishing.md), because segments are now trimmed of Kokoro's own edge silence: `somatic` 2.4s, `default` 1.7s.
