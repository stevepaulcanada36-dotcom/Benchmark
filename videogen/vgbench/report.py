"""Turns ratings (videogen/ratings/*.csv) and automatic measures into results/summary.md and results/metrics.csv.

95% CIs: cluster bootstrap over storyboards (a storyboard's shots, repeats, tasks and raters stay together). For
percentages the reported range is the wider of that and a Wilson interval on the number of clips, because with few
storyboards a bootstrap of identical results collapses to zero width ("100% (100-100%)"), which is not certainty.
Model comparisons: paired bootstrap over the storyboards both models have; "can't tell apart" when the 95% range of the
difference includes zero.
Rater consistency: hidden repeat tasks, compared with the first rating of the same clip.
"""
import json
from datetime import date

import numpy as np
import pandas as pd

from .core import WORK, seeds_set
from .items import SB_BY_ID

B = 2000
TEXT_SHOTS = {"SB1-1", "SB1-2", "SB4-1", "SB4-2", "SB4-3"}   # lantern sign and errands card


def load():
    key = json.loads((WORK / "rating" / "key_DO_NOT_OPEN_BEFORE_RATING.json").read_text(encoding="utf-8"))
    files = sorted((WORK / "ratings").glob("*.csv"))
    if not files:
        raise SystemExit("No ratings yet: save the CSV from the rating page into videogen/ratings/.")
    r = pd.concat([pd.read_csv(f, dtype=str) for f in files], ignore_index=True)
    k = pd.DataFrame.from_dict(key, orient="index").reset_index(names="task")
    r = r.merge(k, on=["task", "type"], how="left")
    r["sb"] = r["sb"].fillna(r["cid"].str.split("-").str[0])
    return r


def boot(df, value, rng, stat=np.mean):
    """Estimate and 95% CI, resampling storyboards."""
    df = df.dropna(subset=[value])
    if df.empty:
        return np.nan, np.nan, np.nan
    groups = {g: d[value].to_numpy(float) for g, d in df.groupby("sb")}
    keys = list(groups)
    est = stat(np.concatenate(list(groups.values())))
    sims = []
    for _ in range(B):
        pick = rng.choice(len(keys), len(keys))
        sims.append(stat(np.concatenate([groups[keys[i]] for i in pick])))
    lo, hi = np.percentile(sims, [2.5, 97.5])
    return est, lo, hi


def wilson(k, n, z=1.96):
    if n == 0:
        return np.nan, np.nan
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, c - h), min(1.0, c + h)


def paired(da, db, value, rng):
    """Difference in means (a - b) with a 95% range, resampling the storyboards both have."""
    da, db = da.dropna(subset=[value]), db.dropna(subset=[value])
    ga = {g: d[value].to_numpy(float) for g, d in da.groupby("sb")}
    gb = {g: d[value].to_numpy(float) for g, d in db.groupby("sb")}
    keys = sorted(set(ga) & set(gb))
    if not keys:
        return dict(diff=np.nan, lo=np.nan, hi=np.nan, p_a_higher=np.nan, storyboards=0)
    mean = lambda G, ks: np.concatenate([G[k] for k in ks]).mean()
    diff = mean(ga, keys) - mean(gb, keys)
    sims = []
    for _ in range(B):
        ks = [keys[i] for i in rng.choice(len(keys), len(keys))]
        sims.append(mean(ga, ks) - mean(gb, ks))
    sims = np.array(sims)
    lo, hi = np.percentile(sims, [2.5, 97.5])
    return dict(diff=diff, lo=lo, hi=hi, p_a_higher=float((sims > 0).mean() + 0.5 * (sims == 0).mean()), storyboards=len(keys))


def qwk(a, b, k=5):
    """Quadratic-weighted Cohen's kappa for two lists of 1..k ratings."""
    a, b = np.asarray(a, int) - 1, np.asarray(b, int) - 1
    if len(a) < 2:
        return np.nan
    O = np.zeros((k, k))
    for x, y in zip(a, b):
        O[x, y] += 1
    W = np.array([[(i - j) ** 2 for j in range(k)] for i in range(k)]) / (k - 1) ** 2
    E = np.outer(O.sum(1), O.sum(0)) / O.sum()
    return 1 - (W * O).sum() / max((W * E).sum(), 1e-12)


def agreement(r):
    """Judge vs people on the tasks both rated: per question, how often they match."""
    isj = r.rater.fillna("").str.startswith("judge:")
    J, H = r[isj], r[~isj]
    if J.empty or H.empty:
        return pd.DataFrame()
    from .rate import CLIP_Q, PAIR_Q, SB_Q
    rows = []
    for typ, qs in (("clip", CLIP_Q), ("storyboard", SB_Q), ("pair", PAIR_Q)):
        j = J[J.type == typ].drop_duplicates("task").set_index("task")
        for q, kind, text in qs:
            h = H[(H.type == typ)][["task", q]].dropna()
            h = h[h.task.isin(j.index)]
            if h.empty:
                continue
            a, b = h[q].to_numpy(), j.loc[h.task, q].to_numpy()
            row = dict(type=typ, question=q, n=len(h), exact=float(np.mean(a == b)))
            if kind == "scale":
                fa, fb = pd.to_numeric(pd.Series(a), errors="coerce"), pd.to_numeric(pd.Series(b), errors="coerce")
                ok = fa.notna() & fb.notna()
                row.update(within_1=float(np.mean(np.abs(fa[ok] - fb[ok]) <= 1)) if ok.any() else np.nan,
                           qwk=qwk(fa[ok], fb[ok]) if ok.sum() > 1 else np.nan,
                           judge_minus_you=float((fb[ok] - fa[ok]).mean()) if ok.any() else np.nan)
            rows.append(row)
    return pd.DataFrame(rows)


def report():
    rng = np.random.default_rng(2453)
    r_all = load()
    AG = agreement(r_all)
    isj = r_all.rater.fillna("").str.startswith("judge:")
    # Main tables: people's ratings when someone rated every task, else the judge's (and say which).
    people_full = (~isj).any() and r_all[~isj].task.nunique() >= r_all.task.nunique() * 0.9
    r = r_all[~isj] if people_full or not isj.any() else r_all[isj]
    source = "people" if (people_full or not isj.any()) else "LLM judge (" + ", ".join(sorted(r.rater.unique())) + ")"
    num = lambda s: pd.to_numeric(s, errors="coerce")
    clip = r[(r.type == "clip") & r.get("repeat_of", pd.Series(index=r.index)).isna()].copy()
    rep = r[(r.type == "clip") & r.get("repeat_of", pd.Series(index=r.index)).notna()].copy()
    sbt, pair = r[r.type == "storyboard"].copy(), r[r.type == "pair"].copy()
    for c in ("identity", "objects", "motion", "realism", "prompt"):
        clip[c] = num(clip[c]) if c in clip else np.nan     # older rating CSVs have no realism column
    clip["within"] = clip[["identity", "objects", "motion"]].mean(axis=1)
    clip["sound_n"] = num(clip["sound"])
    clip["text_ok"] = clip["text"].map({"yes": 1.0, "partly": 0.5, "no": 0.0})
    clip.loc[~clip.cid.isin(TEXT_SHOTS), "text_ok"] = np.nan
    clip["demo_yes"] = (clip["demo"] == "yes").astype(float)
    for c in ("character", "style", "place", "story"):
        sbt[c] = num(sbt[c])
    sbt["state_ok"] = sbt["state"].map({"yes": 1.0, "partly": 0.5, "no": 0.0})
    pair["identical"] = (pair["similar"] == "nearly identical").astype(float)

    models = sorted(r.model.dropna().unique())
    rows = []
    COMPARE = {}

    def add(group, metric, df, col, pctg=False, filt=None):
        for m in models:
            d = df[df.model == m]
            if filt is not None:
                d = d[filt(d)]
            e, lo, hi = boot(d, col, rng)
            v = d[col].dropna()
            row = dict(group=group, metric=metric, model=m, estimate=e, ci_low=lo, ci_high=hi, n=int(len(v)),
                       percent=pctg, storyboards=int(d.loc[v.index, "sb"].nunique()) if len(v) else 0,
                       boot_low=lo, boot_high=hi, wilson_low=np.nan, wilson_high=np.nan,
                       no_variation=bool(len(v) > 1 and v.nunique() == 1))
            if pctg and len(v):
                wl, wh = wilson(v.sum(), len(v))
                row.update(wilson_low=wl, wilson_high=wh, ci_low=min(lo, wl), ci_high=max(hi, wh))
            rows.append(row)
        COMPARE.setdefault((group, metric), (df, col, filt, pctg))

    clip["kind"] = np.where(clip.cid.str.startswith("C1"), "control", "shot")
    add("A. Within one clip (1-5)", "Same character start to end", clip, "identity", filt=lambda d: d.kind == "shot")
    add("A. Within one clip (1-5)", "Objects and background stay put", clip, "objects", filt=lambda d: d.kind == "shot")
    add("A. Within one clip (1-5)", "Smooth, flicker-free motion", clip, "motion", filt=lambda d: d.kind == "shot")
    add("A. Within one clip (1-5)", "Animals and objects move realistically", clip, "realism", filt=lambda d: d.kind == "shot")
    add("A. Within one clip (1-5)", "Realistic wildlife movement (habitat garden shots)", clip, "realism",
        filt=lambda d: (d.kind == "shot") & d.cid.str.startswith("SB2"))
    add("A. Within one clip (1-5)", "Follows the prompt", clip, "prompt", filt=lambda d: d.kind == "shot")
    add("A. Within one clip (1-5)", "Sound fits the picture", clip, "sound_n", filt=lambda d: d.kind == "shot")
    add("A. Within one clip (1-5)", "Real-world control: within-clip consistency", clip, "within", filt=lambda d: d.kind == "control")
    add("A. Within one clip (1-5)", "Game-style shots: within-clip consistency", clip, "within", filt=lambda d: d.kind == "shot")
    add("B. Across the three shots (1-5)", "Same character", sbt, "character")
    add("B. Across the three shots (1-5)", "Same art style", sbt, "style")
    add("B. Across the three shots (1-5)", "Same place", sbt, "place")
    add("B. Across the three shots (1-5)", "Reads as one story", sbt, "story")
    add("B. Across the three shots (1-5)", "Story detail carries over (lantern, sign count, errands card...)", sbt, "state_ok", True)
    add("C. Text and numbers", "Requested text or numbers correct", clip, "text_ok", True)
    add("D. Repeatability", "Same prompt + same seed looks nearly identical", pair, "identical", True, filt=lambda d: d.pair == "same seed")
    add("D. Repeatability", "Same prompt + new seed looks nearly identical", pair, "identical", True, filt=lambda d: d.pair == "new seed")
    add("D. Repeatability", "Same prompt, generated again (no seed), looks nearly identical", pair, "identical", True,
        filt=lambda d: d.pair == "generate again")
    add("E. Hackathon demo", "Clips rated usable in a 1-minute demo", clip, "demo_yes", True, filt=lambda d: d.kind == "shot")
    M = pd.DataFrame(rows)

    # can we tell the models apart? every pair, every metric, paired on storyboards
    cmp_rows = []
    for (group, metric), (df, col, filt, pctg) in COMPARE.items():
        sub = df[filt(df)] if filt is not None else df
        for i, a in enumerate(models):
            for b in models[i + 1:]:
                x = paired(sub[sub.model == a], sub[sub.model == b], col, rng)
                if np.isnan(x["diff"]):
                    continue
                verdict = (f"too few storyboards ({x['storyboards']})" if x["storyboards"] < 3 else
                           f"{a} higher" if x["lo"] > 0 else f"{b} higher" if x["hi"] < 0 else "can't tell apart")
                cmp_rows.append(dict(group=group, metric=metric, a=a, b=b, percent=pctg, verdict=verdict, **x))
    CMP = pd.DataFrame(cmp_rows)

    # rater consistency: hidden repeats vs first rating
    rc = []
    if not rep.empty:
        first = r[r.type == "clip"].set_index(["rater", "task"])
        for c in ("identity", "objects", "motion", "realism", "prompt"):
            if c not in rep:
                continue
            a, b = [], []
            for _, x in rep.iterrows():
                if (x.rater, x.repeat_of) in first.index:
                    v0, v1 = num(pd.Series([first.loc[(x.rater, x.repeat_of), c], x[c]]))
                    if not (np.isnan(v0) or np.isnan(v1)):
                        a.append(v0), b.append(v1)
            if a:
                rc.append(dict(question=c, pairs=len(a), exact=np.mean(np.equal(a, b)),
                               within_1=np.mean(np.abs(np.subtract(a, b)) <= 1), qwk=qwk(a, b)))
    RC = pd.DataFrame(rc)

    # automatic measures vs human ratings
    ag = []
    auto_p = WORK / "results" / "auto.csv"
    if auto_p.exists():
        A = pd.read_csv(auto_p)
        j = clip.merge(A, on=["model", "cid"], how="inner", suffixes=("", "_a"))
        if len(j) > 3:
            ag.append(("Flicker (lower = steadier) vs 'smooth motion' rating", j["flicker"].corr(j["motion"], method="spearman"), len(j)))
            ag.append(("Pops vs 'objects stay put' rating", j["pops"].corr(j["objects"], method="spearman"), len(j)))
        sbA = A[A.kind == "shot"].groupby(["model", "sb"])["palette_within"].mean().reset_index()
        js = sbt.merge(sbA, on=["model", "sb"])
        if len(js) > 3:
            ag.append(("Colour difference between shots vs 'same art style' rating", js["palette_within"].corr(js["style"], method="spearman"), len(js)))
    out = WORK / "results"
    out.mkdir(exist_ok=True)
    M.to_csv(out / "metrics.csv", index=False)
    CMP.to_csv(out / "comparisons.csv", index=False)

    def cell(x):
        if np.isnan(x.estimate):
            return "n/a"
        f = (lambda v: f"{v * 100:.0f}%") if x.percent else (lambda v: f"{v:.2f}")
        return f"{f(x.estimate)} ({f(x.ci_low)}-{f(x.ci_high)})"

    L = ["# VideoGenBench results", "",
         f"Generated {date.today()}. Tables below use: {source}. All raters on file: {', '.join(sorted(r_all.rater.dropna().unique()))}. "
         f"Each cell: estimate (95% CI, cluster bootstrap over storyboards). 1-5 scales: 5 = strongly agree.", ""]
    for g, d in M.groupby("group", sort=True):
        L += [f"## {g}", "", "| Metric | " + " | ".join(models) + " |", "|---|" + "---|" * len(models)]
        for met in dict.fromkeys(d.metric):
            L.append(f"| {met} | " + " | ".join(cell(d[(d.metric == met) & (d.model == m)].iloc[0]) for m in models) + " |")
        L.append("")
    nsb = int(M.storyboards.max()) if len(M) else 0
    L += ["## How sure are we?", "",
          f"- Every range is a 95% interval from resampling the **{nsb} storyboards**. With so few, the ranges are rough: "
          "one storyboard more or less can move an estimate a lot, and a bootstrap over 4 groups can only produce a few "
          "dozen different resamples.",
          "- For percentages, the range shown is the wider of the storyboard bootstrap and a Wilson interval on the number of "
          "clips. So a model that got all of 5 text shots right shows 100% (57-100%), not 100% (100-100%).",
          f"- {int(M.no_variation.sum())} of {len(M.dropna(subset=['estimate']))} cells had the same answer for every clip "
          "(often all 5s). Their range shows only which storyboards were sampled, not how wrong the rater could be.",
          "- Not in any range: whether the rater (here an LLM judge) is right at all, the judge's leniency, a Google judge "
          "rating a Google model, and Veo rewriting prompts (`enhance_prompt`).", ""]
    if not CMP.empty:
        sig = CMP[CMP.verdict.str.endswith("higher")]
        L += ["## Can we tell the models apart?", "",
              f"Paired on the same storyboards. Of {len(CMP)} model-vs-model comparisons, **{len(sig)}** have a 95% range "
              "that excludes zero; the rest cannot be told apart with this data (a verdict needs at least 3 shared "
              "storyboards). With 4 storyboards, treat even those as leads, not proof.", "", "| Metric | Comparison | Difference (95% range) | Verdict |", "|---|---|---|---|"]
        fm = lambda v, p: f"{v * 100:+.0f} pts" if p else f"{v:+.2f}"
        fr = lambda x: f"{fm(x.diff, x.percent)} ({fm(x.lo, x.percent)} to {fm(x.hi, x.percent)})"
        for x in CMP.sort_values(["verdict", "metric"], key=lambda c: ~c.str.endswith("higher") if c.name == "verdict" else c).itertuples():
            L.append(f"| {x.metric} | {x.a} - {x.b} | {fr(x)} | {x.verdict} |")
        L.append("")
    noseed = [m for m in models if not seeds_set(m)]
    if noseed:
        L += [f"Note: seeds could not be set for {', '.join(noseed)} (clips made in the web app), so for "
              "that model the 'same seed' pair is just a second try with the same prompt, like the 'new seed' pair.", ""]
    L += ["## Storyboards, by hackathon judging criterion", "", "| Storyboard | Serves | Demo-usable shots | Cross-shot character |",
          "|---|---|---|---|"]
    for sid, sb in SB_BY_ID.items():
        d = clip[(clip.sb == sid) & (clip.kind == "shot")]
        s = sbt[sbt.sb == sid]
        L.append(f"| {sb['name']} | {', '.join(sb['criteria'])} | {d.demo_yes.mean() * 100:.0f}% | "
                 f"{s.character.mean():.1f} |" if len(d) else f"| {sb['name']} | {', '.join(sb['criteria'])} | n/a | n/a |")
    L += ["", "## Rater consistency (hidden repeats)", ""]
    if RC.empty:
        L.append("No repeat pairs rated yet.")
    else:
        L += ["| Question | Pairs | Same score | Within 1 point | Weighted kappa |", "|---|---|---|---|---|"]
        L += [f"| {x.question} | {x.pairs} | {x.exact * 100:.0f}% | {x.within_1 * 100:.0f}% | {x.qwk:.2f} |" for x in RC.itertuples()]
    L += ["", "## Does the LLM judge agree with you?", ""]
    if AG.empty:
        L.append("Not measured yet: rate a sample with `python -m vgbench serve --spot 15`, save the CSV into ratings/, "
                 "and run the report again.")
    else:
        if r_all.rater.fillna("").str.startswith("review:").any():
            L += ["These answers come from a review: the person saw the judge's answers before giving their own, so agreement "
                  "is likely higher than a blind check would show.", ""]
        L += ["Only tasks that both you and the judge rated. Within 1 point and weighted kappa are for 1-5 questions; "
              "'judge minus you' > 0 means the judge is kinder.", "",
              "| Task | Question | Tasks | Same answer | Within 1 point | Weighted kappa | Judge minus you |", "|---|---|---|---|---|---|---|"]
        f = lambda v, pct=False: "" if pd.isna(v) else (f"{v * 100:.0f}%" if pct else f"{v:.2f}")
        L += [f"| {x.type} | {x.question} | {x.n} | {f(x.exact, True)} | {f(getattr(x, 'within_1', np.nan), True)} | "
              f"{f(getattr(x, 'qwk', np.nan))} | {f(getattr(x, 'judge_minus_you', np.nan))} |" for x in AG.itertuples()]
        AG.to_csv(out / "judge_agreement.csv", index=False)
    L += ["", "## Do the automatic measures agree with the ratings?", ""]
    L += [f"- {a}: Spearman {c:.2f} (n = {n})" for a, c, n in ag] or ["Run `python -m vgbench auto` first."]
    (out / "summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("Wrote videogen/results/summary.md and metrics.csv")
