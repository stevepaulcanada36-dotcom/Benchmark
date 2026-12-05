"""Builds docs/spotcheck.html: a reader-facing dashboard that puts the person's spot-check ratings next to the
LLM judge's, task by task, so a reader can see where the judge agrees with a person and where it does not.

Run after rating with `python -m vgbench serve --spot 15`, saving the CSV into videogen/ratings/ and running
`python -m vgbench report`:
    python -m vgbench spotpage
Writes docs/spotcheck.html, one small still per shot in docs/media/spot/ (the clips themselves stay local) and
videogen/results/spotcheck_summary.json, which site/build.py reads to report the check and link to the page.
"""
import json
import subprocess
from html import escape

import numpy as np
import pandas as pd

from .core import WORK, clip_path, load_config
from .items import SB_BY_ID, clips
from .rate import CLIP_Q, SB_Q
from .report import B, agreement, load, qwk

DOCS = WORK.parent / "docs"
STILLS = DOCS / "media" / "spot"

SHORT = {"identity": "Character stays the same", "objects": "Objects stay put", "motion": "Smooth motion",
         "realism": "Natural movement", "prompt": "Shows what the prompt asks", "text": "Text is right",
         "sound": "Sound fits", "demo": "Would use in a demo", "character": "Same character in all shots",
         "style": "Same art style", "place": "Same place", "state": "Story detail carries over",
         "story": "Reads as one story"}


def ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return "ffmpeg"


def still(src, out):
    """One representative frame, 320 px wide (FFmpeg's thumbnail filter picks a typical frame, not a blurred one)."""
    if out.exists() or not src.exists():
        return out.exists()
    out.parent.mkdir(parents=True, exist_ok=True)
    p = subprocess.run([ffmpeg(), "-loglevel", "error", "-y", "-i", str(src), "-vf", "thumbnail,scale=320:-2",
                        "-frames:v", "1", "-q:v", "4", str(out)], capture_output=True)
    return p.returncode == 0 and out.exists()


def build():
    cfg = load_config()
    r = load()
    isj = r.rater.fillna("").str.startswith("judge:")
    H, J = r[~isj], r[isj].drop_duplicates("task")
    both = sorted(set(H.task) & set(J.task))
    if not both:
        raise SystemExit("No task has both your rating and the judge's yet. Rate with `python -m vgbench serve --spot 15`, "
                         "save the CSV into videogen/ratings/, then run this again.")
    label = {m["name"]: m.get("model_id", m["name"]) for m in cfg["models"]}
    prompt = {c["cid"]: c["prompt"] for c in clips(cfg)}
    judge_name = J.rater.iloc[0].split(":", 1)[1]
    review = H[H.task.isin(both)].rater.fillna("").str.startswith("review:").all()   # saw the judge's answers first

    tasks, pairs = [], []        # pairs: one row per 1-5 question both answered, for the pooled numbers
    for t in both:
        h, j = H[H.task == t].iloc[0], J[J.task == t].iloc[0]
        typ, model = h.type, h.model
        if typ == "clip":
            shots, text, qs = [h.cid], prompt.get(h.cid, ""), CLIP_Q
        elif typ == "storyboard":
            sb = SB_BY_ID[h.sb]
            shots = [f"{sb['id']}-{s}" for s, _ in sb["shots"]]
            text, qs = " | ".join(f"Shot {s}: {x}" for s, x in sb["shots"]), SB_Q
        else:
            continue
        imgs = []
        for cid in shots:
            out = STILLS / f"{t}_{cid}.jpg"
            if still(clip_path(model, cid), out):
                imgs.append(f"media/spot/{out.name}")
        rows = []
        for q, kind, _ in qs:
            you, jd = h.get(q), j.get(q)
            if pd.isna(you) or pd.isna(jd):
                continue
            row = dict(q=q, label=SHORT.get(q, q), scale=kind == "scale", you=str(you), judge=str(jd))
            if kind == "scale":
                row["gap"] = int(jd) - int(you)
                pairs.append(dict(sb=h.sb, q=q, you=int(you), judge=int(jd)))
            rows.append(row)
        tasks.append(dict(task=t, type=typ, model=label.get(model, model), shots=shots, imgs=imgs, prompt=text, rows=rows,
                          you_note=str(h.get("note") or "") if not pd.isna(h.get("note")) else "",
                          judge_note=str(j.get("note") or "") if not pd.isna(j.get("note")) else ""))

    P = pd.DataFrame(pairs)
    rng = np.random.default_rng(cfg["seed"])
    gap = (P.judge - P.you).to_numpy(float)
    groups = {g: (d.judge - d.you).to_numpy(float) for g, d in P.groupby("sb")}
    keys = list(groups)
    sims = [np.concatenate([groups[keys[i]] for i in rng.choice(len(keys), len(keys))]).mean() for _ in range(B)]
    lo, hi = np.percentile(sims, [2.5, 97.5])
    summary = dict(tasks=len(tasks), answers=len(P), storyboards=P.sb.nunique(), same=float(np.mean(gap == 0)),
                   within1=float(np.mean(np.abs(gap) <= 1)), mean_gap=float(gap.mean()), lo=float(lo), hi=float(hi),
                   kappa=float(qwk(P.you, P.judge)), judge=judge_name, mode="review" if review else "blind")
    AG = agreement(r)
    num = lambda a, c: None if c not in a or pd.isna(a[c]) else float(a[c])
    perq = [] if AG.empty else [dict(label=SHORT.get(a["question"], a["question"]), type=a["type"], n=int(a["n"]),
                                     exact=float(a["exact"]), within1=num(a, "within_1"), gap=num(a, "judge_minus_you"))
                                for _, a in AG.iterrows()]
    DOCS.mkdir(exist_ok=True)
    page = PAGE.replace("__DATA__", json.dumps(dict(summary=summary, perq=perq, tasks=tasks)))
    page = page.replace("__LEAD__", LEAD_REVIEW if review else LEAD_BLIND).replace("__JUDGE__", escape(judge_name))
    (DOCS / "spotcheck.html").write_text(page, encoding="utf-8")
    (WORK / "results").mkdir(exist_ok=True)
    (WORK / "results" / "spotcheck_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(f"Wrote docs/spotcheck.html: {len(tasks)} tasks, {len(P)} paired 1-5 answers; same score {summary['same']:.0%}, "
          f"within one point {summary['within1']:.0%}, judge minus you {summary['mean_gap']:+.2f} ({lo:+.2f} to {hi:+.2f}). "
          "Rebuild the main site (python site/build.py) so it links here.")


LEAD_BLIND = ("Every video-generation score on the main page comes from an AI judge (__JUDGE__). Here the author rated a sample of the "
              "same tasks blind, without seeing which model made each clip or what the judge said, on the same questions and the same "
              "1-to-5 scale. Each row below puts the two answers side by side.")
LEAD_REVIEW = ("Every video-generation score on the main page comes from an AI judge (__JUDGE__). Here the author reviewed the judge's "
               "answers on a sample of tasks: the clips were shown with the judge's answers and note already filled in, without the model "
               "name, and the author changed every answer they disagreed with. This is a review, not a blind rating: seeing the judge's "
               "answer first pulls a person toward it, so agreement here is likely higher than a blind check would show.")


PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Judge Spot-Check</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Karla:ital,wght@0,400;0,600;0,700;1,400&family=Source+Serif+4:opsz,wght@8..60,500;8..60,600;8..60,700&display=swap" rel="stylesheet">
<style>
:root{--bg:#14181e;--panel:#1d232b;--panel2:#252c36;--ink:#e8eaed;--ink2:#c9cdd2;--mute:#9aa3ad;--line:#2e3742;--good:#5fbf8f;--bad:#ec7a6e;--warn:#E3B341;--blue:#7EA9EA}
*{box-sizing:border-box}html{background:var(--bg)}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 Karla,"Helvetica Neue",Arial,sans-serif}
.wrap{max-width:1040px;margin:auto;padding:0 16px 64px}a{color:var(--blue)}
h1,h2{font-family:"Source Serif 4",Georgia,serif;font-weight:700;line-height:1.2}h1{font-size:clamp(30px,5vw,44px);margin:28px 0 6px}
h2{font-size:24px;margin:40px 0 8px;padding-top:16px;border-top:1px solid var(--line)}
.kicker{font:600 12px/1 ui-monospace,Consolas,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--mute);margin-top:28px}
.lead{color:var(--ink2);max-width:760px}.back{display:inline-block;margin-top:18px;font-size:15px}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin:22px 0}
.stat{background:var(--panel);border-top:2px solid var(--ink);padding:14px 16px}.stat b{display:block;font-size:30px;font-family:"Source Serif 4",Georgia,serif}
.stat span{color:var(--mute);font-size:14px}.how{background:var(--panel);padding:14px 18px;color:var(--ink2);font-size:15px}
.legend{display:flex;gap:18px;flex-wrap:wrap;align-items:center;margin:8px 0 0;font-size:14px;color:var(--ink2)}
.dot{display:inline-block;width:12px;height:12px;border-radius:50%;vertical-align:-1px;margin-right:6px}
.you{background:var(--ink)}.jd{border:2px solid var(--warn);background:transparent}
.controls{display:flex;gap:18px;flex-wrap:wrap;align-items:center;background:var(--panel);padding:14px 16px;margin:16px 0;position:sticky;top:0;z-index:2}
.controls label{font-size:15px;color:var(--ink2)}.controls input[type=range]{accent-color:var(--warn);width:200px;vertical-align:middle}
.controls output{font-weight:700;color:var(--warn);margin-left:6px}
.pill{background:var(--panel2);color:var(--ink);border:1px solid var(--line);padding:6px 12px;font:inherit;font-size:14px;cursor:pointer}
.pill[aria-pressed=true]{border-color:var(--warn);color:var(--warn)}
table{border-collapse:collapse;width:100%;font-size:15px}th,td{padding:8px 10px;border-bottom:1px solid var(--line);text-align:left}
th{color:var(--mute);font-weight:600}td.n{text-align:right;font-variant-numeric:tabular-nums}
.card{border-top:2px solid var(--line);padding:16px 0 8px}.card.hidden{display:none}
.head{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;color:var(--mute);font-size:14px}
.imgs{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:6px;margin:10px 0}.imgs img{width:100%;display:block}
.imgs figcaption{font-size:12px;color:var(--mute)}.prompt{color:var(--ink2);font-size:14.5px;margin:6px 0 10px}
.row{display:grid;grid-template-columns:minmax(150px,220px) 1fr 70px;gap:12px;align-items:center;padding:7px 0;border-bottom:1px solid var(--line)}
.row .lab{font-size:15px}.row .g{text-align:right;font-weight:700;font-variant-numeric:tabular-nums}
.track{position:relative;height:28px}.track .base{position:absolute;left:0;right:0;top:13px;height:2px;background:var(--line)}
.track .tick{position:absolute;top:8px;width:1px;height:12px;background:var(--line)}.track .tn{position:absolute;top:-2px;font-size:11px;color:var(--mute);transform:translateX(-50%)}
.track .span{position:absolute;top:12px;height:4px}.track .m{position:absolute;top:7px;width:16px;height:16px;border-radius:50%;transform:translateX(-50%)}
.track .m.you{background:var(--ink)}.track .m.jd{border:3px solid var(--warn);background:var(--bg)}
.chips{display:flex;gap:8px;flex-wrap:wrap;font-size:14px}.chip{padding:2px 10px;border:1px solid var(--line)}.chip.jd{border-color:var(--warn)}
.notes{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:10px;font-size:14px;color:var(--ink2)}.notes p{margin:0}
@media(max-width:640px){.row{grid-template-columns:1fr 56px}.row .track{grid-column:1/-1;grid-row:2}.notes{grid-template-columns:1fr}}
.g0{color:var(--good)}.g1{color:var(--warn)}.g2{color:var(--bad)}footer{margin-top:48px;padding-top:16px;border-top:1px solid var(--line);color:var(--mute);font-size:14px}
</style></head><body><div class="wrap">
<a class="back" href="index.html#videogen">← Back to HardInputs Bench</a>
<div class="kicker">Video generation · checking the judge</div>
<h1>Does the AI judge rate clips the way a person does?</h1>
<p class="lead">__LEAD__</p>
<div class="stats" id="stats"></div>
<div class="how"><b>How to read a row.</b> The line runs from 1 (strongly disagree) to 5 (strongly agree).
<div class="legend"><span><i class="dot you"></i>the person</span><span><i class="dot jd"></i>the AI judge</span>
<span class="g0">● same score</span><span class="g1">● 1 point apart</span><span class="g2">● 2 or more apart</span></div>
The number on the right is the judge's score minus the person's: positive means the judge was more generous.</div>
<h2>By question</h2>
<p class="lead" style="font-size:15px">Agreement on each question, over the sampled tasks. With this few tasks a single different answer moves a percentage a lot. “Within 1 point” and “judge minus person” apply only to 1-to-5 questions (– for yes/no questions).</p>
<div style="overflow-x:auto"><table id="perq"></table></div>
<h2>Task by task</h2>
<div class="controls">
<label>Show answers at least <input type="range" id="minGap" min="0" max="4" step="1" value="0" aria-label="Minimum gap between judge and person"><output id="minGapOut">0</output> point(s) apart</label>
<span><button class="pill" data-type="all" aria-pressed="true">All tasks</button> <button class="pill" data-type="clip" aria-pressed="false">Single clips</button>
<button class="pill" data-type="storyboard" aria-pressed="false">Storyboards</button></span>
<span id="shown" style="color:var(--mute);font-size:14px"></span></div>
<div id="cards"></div>
<footer>Author: Allwin Steve Paul Justin Anantharaj · Code and ratings: <a href="https://github.com/stevepaulcanada36-dotcom/Benchmark">github.com/stevepaulcanada36-dotcom/Benchmark</a>
(videogen/ratings/) · STA2453H, University of Toronto, Fall 2026. Stills are one frame per shot; the clips stay in the repository's local folders.</footer>
</div><script>
const D=__DATA__;const S=D.summary;const pct=x=>x==null?'':Math.round(100*x)+'%';const sg=x=>(x>0?'+':'')+x.toFixed(2);
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
document.getElementById('stats').innerHTML=[
 [S.tasks+' tasks',S.answers+' paired 1-to-5 answers from '+S.storyboards+' storyboards'],
 [pct(S.same),S.mode==='review'?'of the judge’s answers were kept unchanged':'of answers got exactly the same score'],
 [pct(S.within1),'were within one point'],
 [sg(S.mean_gap),'judge minus person, on average (95% range '+sg(S.lo)+' to '+sg(S.hi)+', resampling storyboards)'],
 [isFinite(S.kappa)?S.kappa.toFixed(2):'n/a','weighted kappa (1 = perfect agreement, 0 = no better than chance)']]
 .map(([b,s])=>`<div class="stat"><b>${b}</b><span>${s}</span></div>`).join('');
document.getElementById('perq').innerHTML='<tr><th>Question</th><th>Task type</th><th class="n">Tasks</th><th class="n">Same answer</th><th class="n">Within 1 point</th><th class="n">Judge minus person</th></tr>'+
 D.perq.map(q=>`<tr><td>${esc(q.label)}</td><td>${q.type==='clip'?'Single clip':'Storyboard'}</td><td class="n">${q.n}</td><td class="n">${pct(q.exact)}</td><td class="n">${q.within1==null?'–':pct(q.within1)}</td><td class="n">${q.gap==null?'':sg(q.gap)}</td></tr>`).join('');
const X=v=>((v-1)/4*100)+'%';const cls=g=>Math.abs(g)==0?'g0':Math.abs(g)==1?'g1':'g2';const col=g=>Math.abs(g)==0?'var(--good)':Math.abs(g)==1?'var(--warn)':'var(--bad)';
function track(r){const a=+r.you,b=+r.judge,lo=Math.min(a,b),hi=Math.max(a,b);
 return `<div class="track" role="img" aria-label="person ${a}, judge ${b}"><div class="base"></div>${[1,2,3,4,5].map(k=>`<div class="tick" style="left:${X(k)}"></div><div class="tn" style="left:${X(k)}">${k}</div>`).join('')}
 <div class="span" style="left:${X(lo)};width:calc(${X(hi)} - ${X(lo)});background:${col(r.gap)}"></div><div class="m jd" style="left:${X(b)}"></div><div class="m you" style="left:${X(a)}"></div></div>`}
function card(t){return `<div class="card" data-type="${t.type}" data-max="${Math.max(0,...t.rows.filter(r=>r.scale).map(r=>Math.abs(r.gap)))}">
 <div class="head"><span><b style="color:var(--ink)">${t.type==='clip'?'Single clip':'Storyboard, three shots in order'}</b> · ${esc(t.model)}</span><span>task ${t.task}</span></div>
 <div class="imgs">${t.imgs.map((s,k)=>`<figure style="margin:0"><img src="${s}" alt="Frame from shot ${t.shots[k]}" loading="lazy"><figcaption>${t.shots[k]}</figcaption></figure>`).join('')}</div>
 <div class="prompt">${esc(t.prompt)}</div>
 ${t.rows.map(r=>r.scale?`<div class="row" data-gap="${Math.abs(r.gap)}"><div class="lab">${esc(r.label)}</div>${track(r)}<div class="g ${cls(r.gap)}">${sg(r.gap).replace('.00','')}</div></div>`
 :`<div class="row" data-gap="${r.you===r.judge?0:9}"><div class="lab">${esc(r.label)}</div><div class="chips"><span class="chip">person: ${esc(r.you)}</span><span class="chip jd">judge: ${esc(r.judge)}</span></div><div class="g ${r.you===r.judge?'g0':'g2'}">${r.you===r.judge?'same':'differ'}</div></div>`).join('')}
 <div class="notes"><p><b>Person's note:</b> ${esc(t.you_note||'none')}</p><p><b>Judge's note:</b> ${esc(t.judge_note||'none')}</p></div></div>`}
document.getElementById('cards').innerHTML=D.tasks.map(card).join('');
let type='all';const gapIn=document.getElementById('minGap');
function filter(){const g=+gapIn.value;document.getElementById('minGapOut').textContent=g;let n=0;
 document.querySelectorAll('.card').forEach(c=>{let any=false;c.querySelectorAll('.row').forEach(r=>{const ok=+r.dataset.gap>=g;r.style.display=ok?'':'none';any=any||ok});
  const show=(type==='all'||c.dataset.type===type)&&any;c.classList.toggle('hidden',!show);n+=show});
 document.getElementById('shown').textContent=n+' of '+D.tasks.length+' tasks shown';}
gapIn.addEventListener('input',filter);
document.querySelectorAll('.pill').forEach(b=>b.onclick=()=>{type=b.dataset.type;document.querySelectorAll('.pill').forEach(x=>x.setAttribute('aria-pressed',x===b));filter()});
filter();
</script></body></html>"""
