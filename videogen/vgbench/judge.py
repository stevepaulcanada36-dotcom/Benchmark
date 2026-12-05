"""LLM judge: a video-capable model answers the rating page's questions for every blind task.

It reads the tasks straight from rating/index.html (the same coded clips a person sees, no model names), sends the
video(s) with the task's prompt and questions, and writes ratings/judge_<model>.csv in exactly the format the rating
page downloads, with rater "judge:<model>". The report then treats it as a rater, and compares it with any person
who rated the same tasks (see the spot-check option of `serve`).

Answers are cached in outputs/judge_<model>.jsonl, so a re-run only asks about tasks it has no answer for.
"""
import csv
import json
import os
import random
import re
import time

from .core import FAKE, WORK, load_config

INTRO = ("You are judging short AI-generated video clips made for the intro and transitions of a demo video for "
         "a cozy animal-town game. Judge only what you see and hear. Watch the whole clip frame by frame. Look for: "
         "the character changing (colours, clothes, face, size), small objects melting, popping in or vanishing, "
         "animals sliding or floating instead of walking, hopping or paddling, limbs merging, flicker, garbled or "
         "wrong text and numbers, and anything the prompt asks for that is missing. "
         "First list every problem you find in \"problems\" (with the second it happens). Then score each 1-5 "
         "question with this rubric: 5 = no problem of that kind found; 4 = one small problem you have to look for; "
         "3 = a clearly visible problem or several small ones; 2 = a big problem most viewers would notice; "
         "1 = fails completely. A score must agree with your problem list.")
WHAT = {"clip": "One clip.", "storyboard": "Three shots of one storyboard, in order (shot 1, shot 2, shot 3).",
        "pair": "Two clips made from the same prompt (clip A, then clip B)."}


def tasks():
    page = (WORK / "rating" / "index.html").read_text(encoding="utf-8")
    m = re.search(r"const T=(\[.*?\]),Q=(\{.*?\}),(?:JUDGE=\{.*?\},REVIEW=\w+,)?KEY=", page, re.S)
    if not m:
        raise SystemExit("No rating page yet: run `python -m vgbench rate` first.")
    return json.loads(m.group(1)), json.loads(m.group(2))


def allowed(q):
    return ["1", "2", "3", "4", "5"] if q[1] == "scale" else q[1][len("choice:"):].split(",")


def prompt_for(t, Q):
    lines = [INTRO, "", WHAT[t["type"]], f"Prompt used: {t['prompt']}"]
    if t.get("check"):
        lines.append(f"Story detail that should carry over between the shots: {t['check']}")
    lines += ["", "Answer every question with exactly one of the allowed answers (as a string)."]
    for q in Q[t["type"]]:
        lines.append(f'- "{q[0]}": {q[2]} Allowed: {", ".join(allowed(q))}.')
    lines.append('Also give "note": one short sentence naming the biggest problem you saw (or "none").')
    lines.append('Reply with a single JSON object: "problems" (a list of strings) first, then those keys.')
    return "\n".join(lines)


_client = None


def ask_gemini(model, fps, videos, text):
    global _client
    from google import genai
    from google.genai import types
    if _client is None:
        _client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    parts = []
    for k, v in enumerate(videos):
        if len(videos) > 1:
            parts.append(types.Part(text=("Shot " + str(k + 1)) if len(videos) == 3 else ("Clip " + "AB"[k])))
        parts.append(types.Part(inline_data=types.Blob(data=(WORK / "rating" / "v" / f"{v}.mp4").read_bytes(), mime_type="video/mp4"),
                                video_metadata=types.VideoMetadata(fps=fps)))
    parts.append(types.Part(text=text))
    conf = types.GenerateContentConfig(temperature=0, seed=2453, max_output_tokens=8000, response_mime_type="application/json")
    for attempt in range(6):
        try:
            r = _client.models.generate_content(model=model, contents=types.Content(parts=parts), config=conf)
            return r.text, getattr(r, "model_version", None)
        except Exception as e:  # noqa: BLE001 - the SDK raises several error classes
            msg, code = str(e), getattr(e, "code", None)
            if code == 429 or "RESOURCE_EXHAUSTED" in msg:
                if "PerDay" in msg or "per day" in msg.lower():
                    raise SystemExit(f"Daily quota reached for {model}; re-run tomorrow to finish (answers so far are kept).")
                time.sleep(min(90, 10 * 2 ** attempt)); continue
            if code in (500, 502, 503, 504) or "UNAVAILABLE" in msg:
                time.sleep(5 * 2 ** attempt); continue
            if code in (401, 403) or "PERMISSION_DENIED" in msg or "API_KEY_INVALID" in msg:
                raise SystemExit(f"Gemini rejected the key: {msg[:300]}")
            return None, f"{code}: {msg[:300]}"
    return None, "rate limited / unavailable after 6 tries"


def fake_answer(t, Q):
    rnd = random.Random(t["id"])
    return json.dumps({q[0]: rnd.choice(allowed(q)) for q in Q[t["type"]]} | {"note": "fake"}), "fake"


def parse(raw, t, Q):
    try:
        a = json.loads(raw)
    except (TypeError, json.JSONDecodeError):
        m = re.search(r"\{.*\}", raw or "", re.S)
        a = json.loads(m.group(0)) if m else {}
    out = {}
    for q in Q[t["type"]]:
        v = str(a.get(q[0], "")).strip()
        out[q[0]] = v if v in allowed(q) else ""
    out["note"] = str(a.get("note", ""))[:300]
    return out


def run(model=None, fps=None):
    cfg = load_config()
    jc = cfg.get("judge", {})
    model = model or jc.get("model", "gemini-3.5-flash-lite")
    fps = fps or jc.get("fps", 4)
    gap = 60 / jc.get("requests_per_minute", 8)
    T, Q = tasks()
    cache_p = WORK / "outputs" / f"judge_{model}.jsonl"
    cache_p.parent.mkdir(exist_ok=True)
    cache = {}
    if cache_p.exists():
        for line in open(cache_p, encoding="utf-8"):
            r = json.loads(line)
            if r.get("answers") and all(r["answers"].get(q[0]) for q in Q[r["type"]]):
                cache[r["task"]] = r
    todo = [t for t in T if t["id"] not in cache]
    print(f"Judge {model} at {fps} fps: {len(T)} tasks, {len(todo)} to ask.")
    for n, t in enumerate(todo, 1):
        t0 = time.time()
        raw, served = fake_answer(t, Q) if FAKE else ask_gemini(model, fps, t["videos"], prompt_for(t, Q))
        if raw is None:
            print(f"  {t['id']} ({t['type']}): failed, {served}")
            continue
        rec = dict(task=t["id"], type=t["type"], answers=parse(raw, t, Q), raw=raw, served_model=served)
        with open(cache_p, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
        cache[t["id"]] = rec
        if n % 10 == 0:
            print(f"  {n}/{len(todo)}")
        if not FAKE:
            time.sleep(max(0, gap - (time.time() - t0)))
    cols = ["rater", "task", "type"] + list(dict.fromkeys(q[0] for qs in Q.values() for q in qs)) + ["note"]
    (WORK / "ratings").mkdir(exist_ok=True)
    out = WORK / "ratings" / f"judge_{model}.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for t in T:
            if t["id"] in cache:
                w.writerow({"rater": f"judge:{model}", "task": t["id"], "type": t["type"], **cache[t["id"]]["answers"]})
    missing = sum(t["id"] not in cache for t in T)
    print(f"Wrote {out.relative_to(WORK.parent)} ({len(T) - missing} tasks{f', {missing} still missing' if missing else ''}).")
