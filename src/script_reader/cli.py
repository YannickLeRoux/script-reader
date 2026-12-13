"""script-reader command line."""
from __future__ import annotations

import argparse
import sys
import time
from importlib import resources
from pathlib import Path

from . import cache, render
from .assemble import AssemblyError, encode
from .script import ScriptError, parse
from .settings import SettingsError, available_presets, load_preset, resolve
from .voices import LANGUAGES, VOICES


def _err(msg: str) -> int:
    print(f"error: {msg}", file=sys.stderr)
    return 1


def _fmt_time(seconds: float) -> str:
    seconds = int(round(seconds))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def _add_settings_flags(p: argparse.ArgumentParser) -> None:
    p.add_argument("--preset", help="preset name (overrides the Script header)")
    p.add_argument("--narrator", help="voice id, e.g. af_heart (see `voices`)")
    p.add_argument("--speed", type=float, help="base Speed, 1.0 = normal")
    p.add_argument("--paragraph-gap", dest="paragraph_gap", type=float, help="seconds between paragraphs")
    p.add_argument("--format", choices=["mp3", "wav"])


def _load(args):
    path = Path(args.script)
    if not path.is_file():
        raise SettingsError(f"no such Script: {path}")
    script = parse(path.read_text(encoding="utf-8"))
    cli = {k: getattr(args, k) for k in ("preset", "narrator", "speed", "paragraph_gap", "format")}
    settings = resolve(script.header, cli)
    return path, script, settings


def _selection(args):
    lines = render.parse_lines(args.lines) if getattr(args, "lines", None) else None
    return getattr(args, "section", None), lines


def cmd_check(args) -> int:
    from .engine import KokoroEngine
    path, script, settings = _load(args)
    timeline = render.select(script.timeline, *_selection(args))
    plan = render.build_plan(timeline, settings, KokoroEngine())
    cached = sum(cache.has(p.key) for p in plan.segments)
    print(f"{path}: OK")
    print(f"  preset {settings.preset}, narrator {settings.narrator} ({LANGUAGES[settings.language]}), "
          f"speed {settings.speed}, paragraph gap {settings.paragraph_gap}s, {settings.format}")
    if script.sections:
        print(f"  sections: {', '.join(script.sections)}")
    print(f"  segments: {len(plan.segments)} ({cached} cached, {len(plan.segments) - cached} to synthesise)")
    print(f"  silence: {_fmt_time(plan.silence_seconds)}, estimated length: ~{_fmt_time(render.estimate_seconds(plan))}")
    return 0


def cmd_render(args) -> int:
    from .engine import KokoroEngine
    path, script, settings = _load(args)  # whole Script validated before any synthesis
    section, lines = _selection(args)
    preview = section is not None or lines is not None
    timeline = render.select(script.timeline, section, lines)
    engine = KokoroEngine()
    plan = render.build_plan(timeline, settings, engine)
    out = render.output_path(path, settings.format, Path(args.output) if args.output else None, preview)

    start = time.perf_counter()
    tty = sys.stderr.isatty()

    def progress(n, total, kind, p, eta):
        text = p.segment.text if len(p.segment.text) <= 50 else p.segment.text[:47] + "..."
        eta_s = f" ETA {_fmt_time(eta)}" if eta is not None else ""
        line = f"[{n}/{total}] {kind:6} line {p.segment.line}: {text}{eta_s}"
        if tty:
            print("\r\033[K" + line, end="", file=sys.stderr, flush=True)
        elif kind == "synth":
            print(line, file=sys.stderr, flush=True)

    print(f"Rendering {path} with {settings.narrator}, speed {settings.speed} "
          f"(preset {settings.preset}){' [preview]' if preview else ''}", file=sys.stderr)
    stats = render.synthesize(plan, engine, settings, reroll=args.reroll, progress=progress)
    if tty:
        print(file=sys.stderr)
    print("Assembling and normalising...", file=sys.stderr)
    audio = render.assemble_plan(plan)
    encode(audio, out, settings.format, title=path.stem,
           comment=f"narrator={settings.narrator}; preset={settings.preset}; speed={settings.speed}")
    print(f"Wrote {out}\n  length {_fmt_time(render.recording_seconds(audio))}, "
          f"{stats['synthesised']} segments synthesised, {stats['cached']} from cache, "
          f"took {_fmt_time(time.perf_counter() - start)}", file=sys.stderr)
    return 0


def cmd_voices(args) -> int:
    for vid, (lang, grade) in VOICES.items():
        print(f"{vid:12} {LANGUAGES[lang]:13} grade {grade}")
    return 0


def cmd_presets(args) -> int:
    presets = available_presets()
    if args.name:
        values = load_preset(args.name)
        origin, p = presets[args.name]
        print(f"{args.name} ({origin}: {p})")
        for k, v in values.items():
            print(f"  {k}: {v}")
        return 0
    for name, (origin, p) in sorted(presets.items()):
        v = load_preset(name)
        print(f"{name:12} {origin:9} " + ", ".join(f"{k}={v[k]}" for k in v))
    return 0


def cmd_cache(args) -> int:
    n, size = cache.clear()
    print(f"Removed {n} cached segments ({size / 1e6:.1f} MB) from {cache.cache_dir()}")
    return 0


def cmd_guide(args) -> int:
    print((resources.files("script_reader") / "guide.md").read_text(encoding="utf-8"))
    return 0


def cmd_ui(args) -> int:
    import shutil
    import tempfile
    import threading
    import webbrowser

    import uvicorn

    from .engine import KokoroEngine
    from .jobs import JobRunner
    from .server import create_app, find_port

    static = Path(str(resources.files("script_reader") / "ui_static"))
    if not (static / "index.html").is_file():
        return _err("UI not built: run `npm install && npm run build` in web/")
    port = find_port(args.port)
    workdir = Path(tempfile.mkdtemp(prefix="script-reader-ui-"))
    app = create_app(JobRunner(KokoroEngine, workdir), Path.home(), static)
    url = f"http://127.0.0.1:{port}"
    print(f"script-reader UI at {url} (Ctrl-C to stop)", file=sys.stderr)
    if not args.no_browser:
        threading.Timer(1.0, webbrowser.open, args=(url,)).start()
    try:
        # Open progress streams would otherwise hold Ctrl-C until the render ends.
        uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning", timeout_graceful_shutdown=2)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="script-reader", description="Read a Script aloud into a Recording.")
    sub = ap.add_subparsers(dest="command", required=True)

    r = sub.add_parser("render", help="render a Script to a Recording")
    r.add_argument("script")
    r.add_argument("-o", "--output", help="output path (default: next to the Script)")
    r.add_argument("--section", help="preview only this Section")
    r.add_argument("--lines", help="preview only these lines, N or A-B")
    r.add_argument("--reroll", action="store_true", help="re-synthesise the selection, ignoring the cache")
    _add_settings_flags(r)
    r.set_defaults(func=cmd_render)

    c = sub.add_parser("check", help="validate a Script and estimate its length")
    c.add_argument("script")
    c.add_argument("--section")
    c.add_argument("--lines")
    _add_settings_flags(c)
    c.set_defaults(func=cmd_check)

    sub.add_parser("voices", help="list Narrators").set_defaults(func=cmd_voices)
    p = sub.add_parser("presets", help="list presets or show one")
    p.add_argument("name", nargs="?")
    p.set_defaults(func=cmd_presets)
    ca = sub.add_parser("cache", help="manage the synthesis cache")
    ca.add_argument("action", choices=["clear"])
    ca.set_defaults(func=cmd_cache)
    sub.add_parser("guide", help="print the LLM authoring guide").set_defaults(func=cmd_guide)
    u = sub.add_parser("ui", help="open the browser UI")
    u.add_argument("--port", type=int, default=8765, help="first port to try (default 8765)")
    u.add_argument("--no-browser", action="store_true", help="don't open a browser")
    u.set_defaults(func=cmd_ui)
    return ap


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except ScriptError as e:
        return _err(f"{getattr(args, 'script', '')}: {e}")
    except (SettingsError, render.SelectionError, AssemblyError) as e:
        return _err(str(e))
    except KeyboardInterrupt:
        print("\ninterrupted; finished segments are cached, run again to resume", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
