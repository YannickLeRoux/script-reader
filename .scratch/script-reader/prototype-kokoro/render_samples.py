"""PROTOTYPE - throwaway. Listening test for "Which Kokoro voices and Speed sound right?".

Renders one passage of examples/example.txt with several Kokoro voices and speeds via
the official `kokoro` package (Python 3.13 venv: .venv313), inserting our own silence for paragraph gaps and Pauses, then writes
out/listen.html to compare them. Run:  .venv313/bin/python render_samples.py
(The sherpa-onnx route in .venv was rejected: it silently drops words missing from its lexicon.)
"""
import html, json, re, resource, time
from pathlib import Path

import numpy as np
import torch
from kokoro import KPipeline
import soundfile as sf

HERE = Path(__file__).parent
M = HERE / "models/kokoro-multi-lang-v1_0"
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)

VOICES = {v: v for v in ["af_heart", "af_bella", "bf_emma", "am_michael"]}
SPEEDS = [1.0, 0.85]
PARAGRAPH_GAP = 1.5  # seconds, would come from a preset

# Excerpt of examples/example.txt; Pause shortened 20s -> 4s to keep samples short.
PASSAGE = """Begin by lying on your back.

Bend your knees and allow your feet to rest on the ground.

There is nothing to achieve here.

Nothing to demonstrate.

For a moment, simply notice how you have arrived in your body today.

[pause 4s]

Imagine your tailbone is the tip of a paintbrush.

Allow it to draw small, invisible lines in the space around you.

Curves.

Circles.

Spirals.

Let one movement suggest the next."""

FRENCH = """Commencez par vous allonger sur le dos.

Pliez les genoux et laissez vos pieds reposer sur le sol.

Il n'y a rien à accomplir ici.

[pause 3s]

Des courbes.

Des cercles.

Des spirales."""


_PIPES = {}


class Voice:
    """Adapter so render() can call .generate(text, sid=voice_name, speed=)."""
    def generate(self, text, sid, speed):
        lang = sid[0]  # a=US, b=UK, f=French
        if lang not in _PIPES:
            _PIPES[lang] = KPipeline(lang_code=lang, repo_id="hexgrad/Kokoro-82M")
        audio = np.concatenate([a.numpy() for _, _, a in _PIPES[lang](text, voice=sid, speed=speed)])
        return type("A", (), {"samples": audio, "sample_rate": 24000})()


def make_tts(lang="en-us"):
    return Voice()


def units(text):
    """Paragraphs -> ('say', text) / ('pause', seconds)."""
    for para in [p.strip() for p in text.split("\n\n") if p.strip()]:
        m = re.fullmatch(r"\[pause (\d+(?:\.\d+)?)s\]", para)
        yield ("pause", float(m.group(1))) if m else ("say", para)


def render(tts, text, sid, speed, sr_holder, merge_fragments=False):
    items = list(units(text))
    if merge_fragments:  # join consecutive one-word paragraphs into one segment
        merged = []
        for kind, v in items:
            if kind == "say" and len(v.split()) <= 2 and merged and merged[-1][0] == "say" and len(merged[-1][1].split()) <= 4:
                merged[-1] = ("say", merged[-1][1] + " " + v)
            else:
                merged.append((kind, v))
        items = merged
    chunks, synth_s = [], 0.0
    for i, (kind, v) in enumerate(items):
        if kind == "pause":
            chunks[-1:] = chunks[-1:]  # Pause replaces the paragraph gap: drop trailing gap
            if chunks and chunks[-1][0] == "gap":
                chunks.pop()
            chunks.append(("gap", v))
            continue
        t0 = time.perf_counter()
        a = tts.generate(v, sid=sid, speed=speed)
        synth_s += time.perf_counter() - t0
        sr_holder[0] = a.sample_rate
        chunks.append(("audio", np.asarray(a.samples, dtype=np.float32)))
        if i < len(items) - 1 and items[i + 1][0] != "pause":
            chunks.append(("gap", PARAGRAPH_GAP))
    sr = sr_holder[0]
    parts = [c if k == "audio" else np.zeros(int(c * sr), np.float32) for k, c in chunks]
    audio = np.concatenate(parts)
    return audio, sr, synth_s


def main():
    results = []
    tts = make_tts()
    sr = [24000]
    for name, sid in VOICES.items():
        for speed in SPEEDS:
            audio, rate, synth = render(tts, PASSAGE, sid, speed, sr)
            f = f"{name}_speed{speed}.wav"
            sf.write(OUT / f, audio, rate)
            spoken = len(audio) / rate
            results.append(dict(file=f, voice=name, speed=speed, seconds=round(spoken, 1),
                                synth_s=round(synth, 2), note=""))
            print(results[-1])

    # Short-fragment variant: Curves./Circles./Spirals. merged into one segment
    audio, rate, synth = render(tts, PASSAGE, VOICES["af_heart"], 0.85, sr, merge_fragments=True)
    sf.write(OUT / "af_heart_speed0.85_fragments-merged.wav", audio, rate)
    results.append(dict(file="af_heart_speed0.85_fragments-merged.wav", voice="af_heart", speed=0.85,
                        seconds=round(len(audio) / rate, 1), synth_s=round(synth, 2),
                        note="short fragments merged into one segment instead of separate paragraphs"))

    # Determinism: same segment twice
    s = "For a moment, simply notice how you have arrived in your body today."
    a1 = np.asarray(tts.generate(s, sid='af_heart', speed=0.85).samples)
    a2 = np.asarray(tts.generate(s, sid='af_heart', speed=0.85).samples)
    deterministic = a1.shape == a2.shape and bool(np.array_equal(a1, a2))
    maxdiff = round(float(np.max(np.abs(a1 - a2))), 4) if a1.shape == a2.shape else None

    # French (bonus, for the French fog)
    try:
        tts_fr = make_tts("fr")
        audio, rate, synth = render(tts_fr, FRENCH, 'ff_siwis', 0.85, sr)
        sf.write(OUT / "ff_siwis_speed0.85_french.wav", audio, rate)
        results.append(dict(file="ff_siwis_speed0.85_french.wav", voice="ff_siwis", speed=0.85,
                            seconds=round(len(audio) / rate, 1), synth_s=round(synth, 2), note="French bonus"))
    except Exception as e:  # prototype: just report
        print("French failed:", e)

    peak_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    meta = dict(deterministic=deterministic, maxdiff=maxdiff, peak_rss_mb=round(peak_mb),
                paragraph_gap_s=PARAGRAPH_GAP, threads=torch.get_num_threads())
    (OUT / "results.json").write_text(json.dumps(dict(meta=meta, results=results), indent=2))
    write_html(meta, results)
    print(meta)


def write_html(meta, results):
    rows = "\n".join(
        f"<tr><td>{r['voice']}</td><td>{r['speed']}</td><td><audio controls preload=none src='{html.escape(r['file'])}'></audio></td>"
        f"<td>{r['seconds']}s</td><td>{r['synth_s']}s</td><td>{html.escape(r['note'])}</td></tr>"
        for r in results)
    (OUT / "listen.html").write_text(f"""<!doctype html><meta charset=utf-8><title>PROTOTYPE Kokoro listening test</title>
<style>body{{font:15px system-ui;max-width:1000px;margin:2em auto}}td,th{{padding:4px 10px;border-bottom:1px solid #ddd;text-align:left}}</style>
<h1>PROTOTYPE: Kokoro listening test</h1>
<p>The passage is from examples/example.txt. The 20s Pause is shortened to 4s. Paragraph gap {meta['paragraph_gap_s']}s.
All silence is inserted by our code, not by Kokoro.</p>
<p>Peak RAM {meta['peak_rss_mb']} MB, {meta['threads']} threads. Same segment rendered twice gives identical audio: <b>{meta['deterministic']}</b> (max diff {meta['maxdiff']}).</p>
<table><tr><th>Voice</th><th>Speed</th><th>Listen</th><th>Length</th><th>Synth time</th><th>Note</th></tr>{rows}</table>""")


if __name__ == "__main__":
    main()
