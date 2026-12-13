# script-reader web UI: design

Date: 2026-12-13 · Status: approved

## Intent

script-reader is only usable from the command line today. Yannick wants a friendlier way to write, tune and render Scripts: a page in the browser with a text editor, a voice dropdown, controls for every setting, and buttons to preview and to generate the Recording. It is for Yannick alone, on their own machine.

Success: writing or pasting a Script, hearing a Section, tweaking speed or voice, and producing the final MP3 can all happen in one page without touching the terminal (apart from starting it).

## Goals

- Edit a Script in a proper editor: paste, type, or open a file from disk and save it back.
- Choose the Narrator from a dropdown and adjust every setting the CLI offers: preset, Speed, Paragraph gap, format.
- Preview part of a Script and hear it in the page.
- Generate the full Recording with visible progress, then play it, download it, or find it next to the Script.

## Non-goals

- Multiple users, accounts, auth, or access from other machines. The server binds to localhost only.
- Running without the Python tool installed, or as a hosted site.
- Writing UI settings back into the Script's header. Panel changes apply to renders only (see Settings).
- Several Narrators in one Recording, or Tone (neither exists in the engine).
- Rendering several jobs at once.

## Anti-goals (failure even if it works)

- Losing typed text: on reload, on Open, or by closing the tab with unsaved edits.
- A frozen page during a 4-minute render, or no way to tell how long is left.
- Drifting from the CLI: the UI must give the same Recording as `script-reader render` would for the same text and settings, because it uses the same code.

## Constraints

- The existing Python package (Python 3.13, uv, Kokoro on CPU) is the engine. The UI calls `script.parse`, `settings.resolve`, `render.select / build_plan / synthesize / assemble_plan` and `assemble.encode` directly. No shelling out to the CLI.
- Synthesis is slow (the 31-minute example takes about 4 minutes from cold) and loading Kokoro takes several seconds, so the server keeps one engine loaded and runs renders off the request thread.
- `uv tool install .` must keep working on a machine without Node. Node is needed only to change the UI.
- The existing CLI and its tests must keep working unchanged.

## Approaches

1. **React (Vite + TypeScript) front end with a FastAPI server. Chosen.** Full control over the look and the editor; Node is needed to change the UI but not to run it, because the built bundle ships inside the Python package.
2. React from a CDN with no build step. No Node, but no TypeScript or real components, it gets messy as it grows, and it needs the network to load React.
3. A Python UI kit (Gradio or NiceGUI). Fastest to build, but not React, generic-looking and limited in layout, which works against "make it nice".

Yannick asked about React and picked 1.

## Decided with Yannick

- **Who and where:** Yannick only, a local page in the browser.
- **Stack:** React app with a Python server (approach 1).
- **Text source:** a scratch pad by default, with Open and Save for files on disk.
- **Layout A** (mockup in `.superpowers/brainstorm/`): top bar with the app name, the open file's name and saved/edited state, Open and Save. Below it, the editor fills the left; a settings panel on the right stacks Preset, Voice, Speed, Paragraph gap, Format, the Preview selector, and the Preview and Generate buttons. A player and progress bar run along the bottom.
- The behaviour below was proposed in conversation and Yannick confirmed it ("sounds right").

## Behaviour

### Starting

`script-reader ui [--port N] [--no-browser]` starts the server on `127.0.0.1` (default port 8765; if taken, the next free one) and opens the browser at it. Ctrl-C stops it.

### Editor

- Highlights Section headings, `[pause …]` / `[speed …]` Markers and the `---` header.
- Checks the Script as you type (debounced, about 500 ms) with the same parser the CLI uses. A `ScriptError` or `SettingsError` is shown inline on its line, and in a status line under the editor. Preview and Generate are disabled while the Script is invalid.
- The status line also shows the estimated length and how many lines are already cached (what `script-reader check` prints).
- The text, the open file's path and the panel's settings are kept in the browser's local storage, so a reload restores exactly what was there.

### Settings panel

- Shows the effective settings for the current text: defaults, then the preset, then the Script's header (the CLI's order). When the header changes, the panel follows.
- Changing a control makes it an override, shown as modified with a small reset button. Overrides are passed to the server exactly as CLI flags would be, so they win over the header. They are not written into the text.
- **Preset:** dropdown of built-in and user presets.
- **Voice:** dropdown grouped by language (English US, English UK, French), each entry showing the voice id, gender (from the id's second letter) and quality grade, sorted by grade. A ▶ button next to it plays a short fixed sample sentence in that voice at the current speed (synthesised once, then cached).
- **Speed:** slider 0.5–2.0, step 0.05, with the number shown and editable.
- **Paragraph gap:** slider 0–10 s, step 0.1, with an editable number accepting up to 60 s (the validator's range).
- **Format:** MP3 / WAV toggle.

### Preview

- A selector lists each Section by name, plus "Selected text" (enabled when there's a selection in the editor). The default is the Section containing the cursor.
- "Selected text" turns the selection into the line range it covers and previews those lines, like `--lines A-B`.
- Preview renders that part and plays it in the bottom player as soon as it's ready. A Re-roll button next to the player makes a fresh take of the last preview, like `--reroll`.

### Generate

- Renders the whole Script as it is in the editor (including unsaved edits).
- The bottom bar shows `Generating n/total · ETA m:ss` and the line being read, then "Assembling…", then the finished length, and offers Cancel. Cancelling stops after the current line; finished lines stay cached, so generating again resumes.
- When it's done, the Recording loads into the player, with a Download button. If a file is open, the Recording is also written next to it, exactly where the CLI would put it (`example.txt` → `example.mp3`), overwriting as the CLI does, and the bar shows that path.
- Only one render runs at a time; Preview and Generate are disabled while one is running.

### Open and Save

- Open shows a simple file browser served by the server, starting in the open file's folder (or the home folder), limited to the home folder, listing folders and `.txt` / `.md` files.
- Save writes to the open file. With no file open, Save asks for a folder and name (Save As does the same for an open file).
- Opening a file, reloading or closing the tab with unsaved changes asks for confirmation first.

## Architecture (for the builder)

- **Front end:** `web/`, Vite + React + TypeScript. Editor: CodeMirror 6, which gives highlighting and inline error marks. `npm run build` writes the bundle into `src/script_reader/ui_static/`, which is committed so that installing needs no Node.
- **Server:** `src/script_reader/server.py`, FastAPI + uvicorn (new dependencies), serving the bundle and a JSON API under `/api`. One `KokoroEngine` is created lazily and reused. One render job at a time runs in a worker thread; its progress is published over Server-Sent Events.
- **API sketch** (names are the builder's to refine):
  - `GET /api/voices`, `GET /api/presets`
  - `POST /api/check` `{text, overrides, selection?}` → effective settings, sections, error `{line, message}` or estimate and cache counts
  - `POST /api/render` `{text, overrides, kind: "preview"|"full", section?, lines?, reroll, path?}` → job id (409 if one is running)
  - `GET /api/render/{id}/events` (SSE: progress, assembling, done with audio URL and output path, error, cancelled); `DELETE /api/render/{id}` cancels
  - `GET /api/audio/{id}` serves the result; `GET /api/voice-sample/{voice}?speed=`
  - `GET /api/files?dir=`, `GET /api/file?path=`, `PUT /api/file` `{path, text}` (all restricted to the home folder)
- **Cancel** is implemented by the progress callback raising an exception between lines; `render.synthesize` needs no change.
- **Where audio goes:** scratch renders and all previews are written to a temporary folder owned by the server; a full render of an open file is also written next to it. Previews of an open file are not written next to it (they only play in the page).
- **Tests:** pytest for the API with a fake engine (check, render job lifecycle with cancel, file endpoints refusing paths outside home). Front-end tests are left to the builder's judgment.

## Left to the builder

Visual styling within layout A (the mockup's calm light theme is a starting point), component structure, exact API shapes and port handling, how the file browser looks, keyboard shortcuts.

## Calls made in the design (not yet checked by Yannick)

- FastAPI + uvicorn as the server; CodeMirror 6 as the editor.
- The built bundle is committed into the package, so installing needs no Node.
- Previews of an open file play in the page only and are not written to disk next to it (the CLI writes `example.preview.mp3`).
- Generate uses the editor's text, unsaved edits included.
- The voice sample is a fixed sentence at the current speed.
