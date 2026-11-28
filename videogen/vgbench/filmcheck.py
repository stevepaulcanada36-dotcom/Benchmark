"""Evaluates the finished videos (film/teaser.mp4 and film/hackathon.mp4) as a hackathon submission would be seen.

Automatic, from the file: length (must be under 1 minute), loudness (integrated LUFS and true peak), silent
stretches, black frames, frozen picture outside the title and end cards, and, for the narrated video, whether every
line is spoken inside its own shot (from results/film_timeline.csv).

LLM judge (the same Gemini model as `judge`, video and sound together): it first writes down what the narrator says
and when, without being given the script. Comparing that transcript with the script gives a word error rate (can the
voice be understood?) and the gap between when a line is heard and when its shot starts (is it in sync?). Then it
scores the video on the hackathon's criteria (Delightful UX, Polish, Reddity, Daily Content), consistency, pacing,
caption sync and whether it shows real gameplay.

Writes results/film_eval.md and results/film_eval.json. The per-clip benchmark is not touched.
"""
import json
import re
import subprocess

import pandas as pd

from .core import FAKE, WORK, load_config
from .narrate import SCRIPT, TITLE, END, END_LINE, TITLE_LINE, ff

VIDEOS = {"teaser": "film/teaser.mp4", "hackathon": "film/hackathon.mp4"}

FILM_Q = [
    ("narration_matches", "scale_na", "Does each spoken line describe what is on screen at that moment?"),
    ("voice_clear", "scale_na", "Can every word of the narration be understood over the background sound?"),
    ("captions_sync", "scale_na", "Do the on-screen captions match the voice, word for word and in time?"),
    ("sound", "choice:all the way through,gaps,mostly silent", "Is there sound all the way through the video?"),
    ("consistency", "scale", "Do the character and art style stay the same from shot to shot?"),
    ("pacing", "scale", "Does the video flow well (cuts, rhythm, not rushed or dragging)?"),
    ("explains_game", "scale", "After watching once, would a Reddit user know what the game is and what they do in it each day?"),
    ("delightful_ux", "scale", "Hackathon criterion Delightful UX: does it look fun and pleasant to play?"),
    ("polish", "scale", "Hackathon criterion Polish: does it look finished and professional (no glitches, garbled text, audio problems)?"),
    ("reddity", "scale", "Hackathon criterion Reddity: does it feel made for Reddit and its communities?"),
    ("daily_content", "scale", "Hackathon criterion Daily Content: does it give a reason to come back every day?"),
    ("real_gameplay", "choice:yes,no", "Does the video show real footage of the game being played (not generated animation)?"),
]
RUBRIC = ("5 = no problem found; 4 = one small problem you have to look for; 3 = a clearly visible or audible problem "
          "or several small ones; 2 = a big problem most viewers would notice; 1 = fails completely.")


def allowed(kind):
    if kind == "scale":
        return [str(i) for i in range(1, 6)]
    if kind == "scale_na":
        return [str(i) for i in range(1, 6)] + ["no narration"]
    return kind[len("choice:"):].split(",")


def prompt():
    lines = ["You are judging the demo video of a Reddit game for a hackathon (Reddit's Game of the Day). Watch and listen "
             "to the whole video.",
             'First, write down everything the narrator says in "transcript": a list of {"start": seconds, "text": '
             'exact words} for each sentence, in order (an empty list if nobody speaks). Write only what you hear.',
             'Then list every problem you see or hear in "problems" (with the second it happens).',
             f"Then answer each question with exactly one allowed answer (as a string). For 1-5 scales: {RUBRIC}"]
    for k, kind, q in FILM_Q:
        lines.append(f'- "{k}": {q} Allowed: {", ".join(allowed(kind))}.')
    lines.append('Finally "note": one sentence on the single change that would most improve the video.')
    lines.append("Reply with one JSON object with those keys.")
    return "\n".join(lines)


def small_copy(path):
    """A 480p copy for the judge (keeps the inline request under 20 MB); sound kept as is."""
    out = WORK / "film" / f"{path.stem}_480p.mp4"
    subprocess.run([ff(), "-loglevel", "error", "-y", "-i", str(path), "-vf", "scale=-2:480", "-c:v", "libx264", "-crf", "28",
                    "-preset", "fast", "-c:a", "aac", "-b:a", "128k", str(out)], check=True)
    return out


def ask(model, fps, path, text):
    if FAKE:
        return json.dumps({"transcript": [], "problems": [], "note": "fake",
                           **{k: allowed(kind)[-2 if kind != "scale_na" else 3] for k, kind, _ in FILM_Q}}), "fake"
    import os
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    parts = [types.Part(inline_data=types.Blob(data=small_copy(path).read_bytes(), mime_type="video/mp4"),
                        video_metadata=types.VideoMetadata(fps=fps)), types.Part(text=text)]
    conf = types.GenerateContentConfig(temperature=0, seed=2453, max_output_tokens=8000, response_mime_type="application/json")
    r = client.models.generate_content(model=model, contents=types.Content(parts=parts), config=conf)
    return r.text, getattr(r, "model_version", None)


# ---------- automatic measures ----------

def probe(path):
    err = lambda af, extra=(): subprocess.run([ff(), "-hide_banner", "-i", str(path), *extra, "-af", af, "-vn", "-f", "null", "-"],
                                              capture_output=True, text=True).stderr
    info = subprocess.run([ff(), "-hide_banner", "-i", str(path)], capture_output=True, text=True).stderr
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info).groups()
    out = dict(seconds=round(int(h) * 3600 + int(m) * 60 + float(s), 2), has_audio="Audio:" in info)
    if out["has_audio"]:
        e = err("ebur128=peak=true")
        num = lambda pat: float((re.findall(pat, e) or ["nan"])[-1])   # silence reads as -inf
        out["lufs"] = num(r"I:\s+(-?[\d.]+|-inf) LUFS")
        out["true_peak_db"] = num(r"Peak:\s+(-?[\d.]+|-inf) dBFS")
        e = err("silencedetect=n=-45dB:d=1.0")
        starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", e)]
        durs = [float(x) for x in re.findall(r"silence_duration: ([\d.]+)", e)]
        out["silent_stretches"] = len(starts)
        out["silent_seconds"] = round(sum(durs), 2)
    v = lambda vf: subprocess.run([ff(), "-hide_banner", "-i", str(path), "-vf", vf, "-an", "-f", "null", "-"],
                                  capture_output=True, text=True).stderr
    out["black_seconds"] = round(sum(float(x) for x in re.findall(r"black_duration:([\d.]+)", v("blackdetect=d=0.3:pix_th=0.08"))), 2)
    fz = v("freezedetect=n=0.002:d=1.0")
    fs = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", fz)]
    fe = [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", fz)] + [out["seconds"]] * (len(fs) - len(re.findall(r"freeze_end", fz)))
    cards = [(0, TITLE + 0.1), (out["seconds"] - END - 0.1, out["seconds"])] if path.stem == "hackathon" else []
    inside = lambda a, b: any(a >= c0 - 0.05 and b <= c1 + 0.05 for c0, c1 in cards)
    out["frozen_seconds_outside_cards"] = round(sum(b - a for a, b in zip(fs, fe) if not inside(a, b)), 2)
    return out


def alignment():
    p = WORK / "results" / "film_timeline.csv"
    if not p.exists():
        return {}
    t = pd.read_csv(p)
    inside = (t.voice_start >= t.shot_start) & (t.voice_end <= t.shot_end)
    return dict(lines=len(t), lines_inside_their_shot=int(inside.sum()), sped_up=int((t.tempo > 1).sum()),
                max_tempo=float(t.tempo.max()), min_gap_before_cut=round(float((t.shot_end - t.voice_end).min()), 2))


def wer(ref, hyp):
    norm = lambda s: re.sub(r"[^a-z0-9 ]", " ", s.lower()).split()
    r, h = norm(ref), norm(hyp)
    d = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        prev, d[0] = d[0], i
        for j in range(1, len(h) + 1):
            prev, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, prev + (r[i - 1] != h[j - 1]))
    return d[len(h)] / max(1, len(r))


def heard_vs_script(transcript):
    """Word error rate of what the judge heard, and how far each heard line starts from its planned start."""
    p = WORK / "results" / "film_timeline.csv"
    if not p.exists() or not transcript:
        return {}
    t = pd.read_csv(p)
    heard = " ".join(str(x.get("text", "")) for x in transcript)
    offsets = []
    for _, r in t.iterrows():
        best = min(transcript, key=lambda x: wer(r.line, str(x.get("text", ""))), default=None)
        if best is not None and wer(r.line, str(best.get("text", ""))) < 0.5:
            try:
                offsets.append(abs(float(best.get("start", 0)) - r.voice_start))
            except (TypeError, ValueError):
                pass
    return dict(word_error_rate=round(wer(" ".join(t.line), heard), 3), lines_recognised=len(offsets),
                median_start_offset_s=round(float(pd.Series(offsets).median()), 2) if offsets else None,
                max_start_offset_s=round(max(offsets), 2) if offsets else None)


def rewrite():
    write_md(json.loads((WORK / "results" / "film_eval.json").read_text(encoding="utf-8")))


def run():
    cfg = load_config()
    jc = cfg.get("judge", {})
    model, fps = jc.get("model", "gemini-3.5-flash-lite"), jc.get("fps", 4)
    results = {}
    for name, rel in VIDEOS.items():
        path = WORK / rel
        if not path.exists():
            continue
        res = dict(file=rel, auto=probe(path))
        if name == "hackathon":
            res["auto"].update(alignment())
        raw, served = ask(model, fps, path, prompt())
        try:
            a = json.loads(raw)
        except (TypeError, json.JSONDecodeError):
            m = re.search(r"\{.*\}", raw or "", re.S)
            a = json.loads(m.group(0)) if m else {}
        res["judge"] = {k: (str(a.get(k, "")) if str(a.get(k, "")) in allowed(kind) else "") for k, kind, _ in FILM_Q}
        res["judge_model"] = served or model
        res["transcript"] = a.get("transcript", [])
        res["problems"] = a.get("problems", [])
        res["note"] = a.get("note", "")
        if name == "hackathon":
            res["heard"] = heard_vs_script(res["transcript"])
        results[name] = res
        print(f"  {name}: done")
    if not results:
        raise SystemExit("No videos yet: run `python -m vgbench film` and `python -m vgbench narrate`.")
    (WORK / "results").mkdir(exist_ok=True)
    (WORK / "results" / "film_eval.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    write_md(results)
    print("Wrote videogen/results/film_eval.md and film_eval.json")


def write_md(R):
    names = list(R)
    L = ["# Finished video evaluation", "",
         "Two cuts made only from clips already generated (no new credits): **teaser** (the judge's best model per "
         "storyboard, shots in storyboard order, clips' own sound) and **hackathon** (the same clips reordered as a day "
         "in the game, with a spoken line per shot, captions and title and end cards).", "",
         "## Automatic checks", "", "| Check | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
    rows = [("Length (s), must be < 60", "seconds"), ("Integrated loudness (LUFS; online video aims for about -14 to -16)", "lufs"),
            ("True peak (dBFS; keep below -1)", "true_peak_db"), ("Silent stretches over 1 s", "silent_stretches"),
            ("Silent seconds in total", "silent_seconds"), ("Black seconds", "black_seconds"),
            ("Frozen picture outside the cards (s)", "frozen_seconds_outside_cards")]
    for label, k in rows:
        L.append(f"| {label} | " + " | ".join(str(R[n]["auto"].get(k, "n/a")) for n in names) + " |")
    h = R.get("hackathon", {})
    if h.get("auto", {}).get("lines"):
        a = h["auto"]
        L += ["", f"Narration timing (planned): {a['lines_inside_their_shot']} of {a['lines']} lines are spoken entirely "
              f"inside their own shot; {a['sped_up']} needed speeding up (at most x{a['max_tempo']:.2f}); the shortest gap "
              f"between the end of a line and the next cut is {a['min_gap_before_cut']} s."]
    if h.get("heard"):
        x = h["heard"]
        L += ["", f"Narration as heard by the judge (no script given): word error rate {x['word_error_rate']:.0%}; "
              f"{x['lines_recognised']} lines recognised; a heard line starts a median {x['median_start_offset_s']} s "
              f"(at most {x['max_start_offset_s']} s) from its planned start. The judge's timestamps are approximate."]
    L += ["", f"## LLM judge ({R[names[0]]['judge_model']}, sees and hears the whole video)", "",
          "1-5 scales: " + RUBRIC, "", "| Question | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
    for k, _, q in FILM_Q:
        L.append(f"| {q} | " + " | ".join(R[n]["judge"].get(k, "") or "-" for n in names) + " |")
    for n in names:
        L += ["", f"**{n}**: problems the judge listed:"]
        fmt = lambda p: f"{p.get('time', '?')} s: {p.get('description', p)}" if isinstance(p, dict) else str(p)
        L += [f"- {fmt(p)}" for p in R[n]["problems"]] or ["- none"]
        L.append(f"- Its one suggestion: {R[n]['note']}")
    L += ["", "Caveats: the judge is a Google model judging clips made by Google's Gemini Omni Flash (the only model "
          "picked); the hackathon requires real gameplay footage, which neither cut has (generated clips can only be "
          "the intro or transitions around it); and the narration voice is Windows' free built-in voice."]
    (WORK / "results" / "film_eval.md").write_text("\n".join(L) + "\n", encoding="utf-8")
