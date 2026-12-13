# What commands does the CLI offer?

Type: grilling
Status: resolved
Blocked by: 07
Mode: HITL

## Question

The settings flags are fixed by [How are presets and settings structured?](05-presets-and-settings.md). Decide the rest of the CLI:
- the command set (e.g. `render`, `check`/validate-only, `voices`, `presets`) and the tool's name
- output path defaults (next to the Script? same base name?)
- previewing a single Section or line range without rendering the whole Script
- how cache controls from [How does the render cache work?](07-render-cache.md) (re-roll, clear) show up as commands or flags
- progress output during a render

## Answer

Resolved 2026-12-12 by grilling.

**Name and install**: the command is `script-reader`, installed globally with `uv tool install`, pinned to Python 3.13.

**Commands**
| Command | Does |
|---|---|
| `script-reader render SCRIPT` | Produces the Recording |
| `script-reader check SCRIPT` | Validates only, with no synthesis. Prints errors (with line numbers), estimated duration, and segments cached vs. to synthesise |
| `script-reader voices` | Lists Narrators with their language |
| `script-reader presets [NAME]` | Lists presets, or shows what one resolves to |
| `script-reader cache clear` | Empties `~/.cache/script-reader/` |

**`render` options**: the settings flags `--preset`, `--narrator`, `--speed`, `--paragraph-gap`, `--format` (see [How are presets and settings structured?](05-presets-and-settings.md)), plus:
- `-o PATH`: the output path. By default the output goes next to the Script with the same base name and the format's extension (`examples/example.txt` → `examples/example.mp3`). Existing files are overwritten without asking.
- `--section NAME` / `--lines A-B` (or `--lines N`): **preview** only that part, written to `<base>.preview.<ext>`. The full Recording is never overwritten by a preview.
- `--reroll`: ignores the cache for the selected part, or for the whole Script when nothing is selected, and replaces those cached segments (see [How does the render cache work?](07-render-cache.md)). `render --lines 42 --reroll` is the "fresh take of one line" loop.

**Behaviour**
- `render` always validates the **whole** Script before any synthesis, even when previewing a part.
- Progress goes to stderr: per-segment progress with ETA, then a summary (segments synthesised vs. from cache, Recording length, time taken).

## Comments

- 2026-12-12: [What goes in the LLM authoring guide?](10-llm-authoring-guide.md) adds a sixth command, `script-reader guide`, which prints the LLM authoring guide.
