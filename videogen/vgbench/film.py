"""Builds one teaser video from the generated clips: for each storyboard, the model whose three shots scored best,
shots in story order, joined into a single 1280x720, 24 fps MP4 with sound (silence where a model made none).

"Best" uses the ratings in ratings/*.csv (the LLM judge, people, or both): the storyboard task's character, style,
place and story scores plus the shots' realism and demo answers. The choice is written to results/film_choice.csv.
The video goes to film/teaser.mp4 (kept out of git). It is an intro or teaser only: the hackathon demo must show real
gameplay footage.
"""
import subprocess

import imageio_ffmpeg
import numpy as np
import pandas as pd

from .core import WORK, clip_path, load_config
from .items import SB_BY_ID, clips
from .report import load

ORDER = ["SB1", "SB2", "SB4", "SB6", "SB3", "SB5"]


def scores(r):
    num = lambda s: pd.to_numeric(s, errors="coerce")
    sb = r[r.type == "storyboard"].copy()
    sbs = sb.assign(v=sb[["character", "style", "place", "story"]].apply(num).mean(axis=1)).groupby(["model", "sb"]).v.mean()
    cl = r[(r.type == "clip") & r.cid.notna() & ~r.cid.str.endswith("r")].copy()
    cl["v"] = num(cl["realism"]) if "realism" in cl else np.nan
    cl["demo_v"] = cl["demo"].map({"yes": 5, "maybe": 3, "no": 1})
    cls = cl.assign(v=cl[["v", "demo_v"]].mean(axis=1)).groupby(["model", "sb"]).v.mean()
    return pd.concat([sbs.rename("storyboard"), cls.rename("shots")], axis=1).assign(total=lambda d: d.mean(axis=1))


def build():
    cfg = load_config()
    S = scores(load())
    want = {c["sb"] for c in clips(cfg)}
    picks = []
    for sid in [s for s in ORDER if s in want]:
        cand = S.xs(sid, level="sb") if sid in S.index.get_level_values("sb") else pd.DataFrame()
        ok = [m["name"] for m in cfg["models"] if all(clip_path(m["name"], f"{sid}-{s}").exists() for s, _ in SB_BY_ID[sid]["shots"])]
        cand = cand[cand.index.isin(ok)] if len(cand) else cand
        if cand.empty:
            continue
        best = cand.total.idxmax()
        picks.append(dict(sb=sid, name=SB_BY_ID[sid]["name"], model=best, score=round(cand.total.max(), 2),
                          **{f"score_{m}": round(v, 2) for m, v in cand.total.items()}))
    if not picks:
        raise SystemExit("No storyboard has ratings and all three shots yet.")
    (WORK / "results").mkdir(exist_ok=True)
    pd.DataFrame(picks).to_csv(WORK / "results" / "film_choice.csv", index=False)
    files = [clip_path(p["model"], f"{p['sb']}-{s}") for p in picks for s, _ in SB_BY_ID[p["sb"]]["shots"]]
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    args, filt = [], []
    for k, f in enumerate(files):
        args += ["-i", str(f)]
    for k, f in enumerate(files):
        has_audio = "Audio:" in subprocess.run([ff, "-hide_banner", "-i", str(f)], capture_output=True, text=True).stderr
        filt.append(f"[{k}:v]scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,"
                    f"fps=24,format=yuv420p,setsar=1,trim=duration=4,setpts=PTS-STARTPTS[v{k}]")
        filt.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=duration=4,asetpts=PTS-STARTPTS[a{k}]"
                    if has_audio else f"anullsrc=r=48000:cl=stereo,atrim=duration=4[a{k}]")
    filt.append("".join(f"[v{k}][a{k}]" for k in range(len(files))) + f"concat=n={len(files)}:v=1:a=1[v][a]")
    out = WORK / "film" / "teaser.mp4"
    out.parent.mkdir(exist_ok=True)
    subprocess.run([ff, "-loglevel", "error", "-y", *args, "-filter_complex", ";".join(filt), "-map", "[v]", "-map", "[a]",
                    "-c:v", "libx264", "-crf", "20", "-preset", "medium", "-c:a", "aac", "-b:a", "160k",
                    "-movflags", "+faststart", str(out)], check=True)
    for p in picks:
        print(f"  {p['name']}: {p['model']} (score {p['score']})")
    print(f"Wrote {out.relative_to(WORK.parent)}: {len(files)} shots, about {len(files) * 4} s. Choice in results/film_choice.csv.")
