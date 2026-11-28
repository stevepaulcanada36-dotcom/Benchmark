# VideoGenBench (Benchmark 6): is AI-generated video consistent enough for a short game demo?

**The use case.** A solo developer has to make a demo video of under one minute for a game hackathon (here, Reddit's
Game of the Day hackathon on Devvit, judged on Delightful UX, Polish, Reddity and Daily Content). Can an AI video
model, here through ElevenLabs, produce intro shots, transitions and story beats that stay consistent enough to cut
together? A video where the hero changes colour between shots, or the festival sign reads "10 / 30" as "1O / 3O", looks
unpolished. This benchmark measures exactly those failures.

> **Hackathon rule to keep in mind:** the demo video "should include footage that shows the Project functioning".
> Generated clips can only be the intro, transitions or a story teaser around real gameplay footage, not a
> replacement for it. Check that your ElevenLabs plan lets you use the clips publicly.

## What is generated

Six **storyboards** of three shots each, built around the real features of our Reddit daily game (Willowvale, a
cozy animal town): the Community Night Festival, the habitat garden and its wildlife, the Home Designer, daily
errands, travel between towns and the night lighting. All shots feature the same character (Mira, a fox with a green
scarf and straw hat) in the same cozy 2D village style. Every shot repeats the character and style description word
for word, so any drift between shots comes from the model. Each storyboard has a built-in **story detail that must
carry over**, which the rater checks:

| Storyboard | What must stay consistent | Judging criterion it serves |
|---|---|---|
| Community Night Festival | Same lilac lantern with a paw symbol; sign reads 10 / 30, then 11 / 30 | Reddity, Daily Content |
| Habitat garden wildlife | Same pond, bird bath and log pile; frog, duck and hedgehog move like real animals | Delightful UX, Polish |
| Home Designer | Same cottage, door and windows; only the wall colour changes | Polish, Delightful UX |
| Daily errands | Errands card counts 1 / 3, 2 / 3, 3 / 3; same rabbit neighbour | Daily Content, Delightful UX |
| Travel between towns | Same Mira and green bus; each town keeps its own light (fireflies, sky lanterns, petals) | Delightful UX, Reddity |
| Same street, day to night | Only the light changes; houses, lamp posts and bench identical | Polish, Daily Content |

Plus, for every storyboard, shot 1 again with the **same seed** and with a **new seed** (is the model repeatable?),
and a **real-world control** (hands clapping three times on a table) to separate "bad at cartoons" from "bad at
consistency". That is 32 clips of 4 seconds per model.

## What is measured

**By you, on a blind rating page** (model names hidden, order shuffled; about 35 minutes per model):

| Task | Questions |
|---|---|
| One clip | Same character start to end; objects stay put (no melting or popping); smooth motion (no flicker); animals and objects move realistically (a frog hops, a duck paddles, nothing slides or floats); follows the prompt (actions, counts, colours), each 1-5. Text and numbers correct (yes / partly / no). Sound fits (1-5). **Would you use it in a 1-minute demo?** (yes / maybe / no) |
| Storyboard (3 shots side by side) | Same character; same art style; same place; reads as one story, each 1-5. Story detail carries over (yes / partly / no) |
| Pair (same prompt, twice) | Nearly identical / same scene with small differences / clearly different |

15% of single-clip tasks come back later under a new code. Comparing your two ratings of the same clip gives your
own **rater consistency** (same score, within 1 point, weighted kappa), so the report shows how much to trust a single
rater. More raters can rate the same page; their CSVs are combined automatically.

**Automatically, from the frames** (`auto`): flicker (frame-to-frame change), pops (sudden jumps), colour-palette
distance between the shots of a storyboard, pixel difference between same-seed repeats, duration and whether there is
an audio track. The report shows how well each one agrees with your ratings (Spearman), which tells you whether the
cheap automatic check could replace a person next time.

**Statistics**: 95% CIs from a cluster bootstrap over storyboards (a storyboard's shots, repeats and ratings stay
together), as in the other benchmarks.

## Run (from `videogen/`, venv active)

```powershell
python -m vgbench plan                     # writes prompts.csv: 32 prompts with file names and seeds
python -m vgbench generate                 # through the API: needs the ElevenLabs Pro plan; resumes; spending guard in config.yaml
#   or, without Pro: open checklist.html (written by plan), make each clip in the ElevenLabs web app with its
#   Copy prompt / Copy file name buttons, tick it off, then import (add --no-seed if the web app has no seed box)
python -m vgbench import C:\path\to\downloads --model veo-3.1-fast
python -m vgbench auto                     # automatic measures, free
python -m vgbench rate                     # builds rating/index.html
python -m vgbench serve                    # opens it at http://localhost:8766 (videos do not play from the file itself); rate, Download the CSV into ratings/
python -m vgbench report                   # results/summary.md and metrics.csv
```

To compare models, add them under `models:` in `config.yaml` (use the model id ElevenLabs shows) and generate each.
`pytest -q tests` runs the whole pipeline with fake clips and simulated ratings for free, in a temp folder.

**Cost.** Not measured yet: the API answered HTTP 402 ("requires a Pro plan or above") before any clip was made, and
failed generations are not charged. Measure it on one clip first with `python cost_probe.py`.

## The run of 28 Nov 2026 (ElevenLabs web app, Creator plan)

The API needs the Pro plan, so the clips were made in the ElevenLabs web app (Image & Video), which lists 44 video
models. With about 105,000 credits left, three low-cost text-to-video models were compared on a reduced set: 4
storyboards (Night Festival, habitat garden wildlife, daily errands, same street day to night), 3 shots each, plus one
"generate again" repeat of shot 1 for the festival and the garden: **14 clips per model, 42 in total**. Settings: 4 s,
720p, 16:9, "Auto-improve unclear prompts" off, no seed (the web app has none). Every prompt was typed exactly as in
`prompts.csv`.

| Model (as named in the web app) | Credits per 4 s clip | Picture | Sound |
|---|---|---|---|
| Gemini Omni Flash 1.2 | 1,715.5 | 1280x720, 4.03 s | yes |
| Seedance 1 Pro | 1,248.2 | 1248x704, 4.04 s | no |
| Veo 3.1 Lite | 1,211.9 | 1280x720, 4.01 s | yes |

Credits per clip are the web app's own price for each generation; `results/generation_log.csv` lists every clip with
its generation id, price and time. Two caveats from the generation records: Veo 3.1 Lite's records show
`enhance_prompt: true` even though the web app's auto-improve switch was off (the other two models record no such
field), so Veo may have rewritten the prompts; and one extra clip (the duck shot) was made by mistake with
Seedance 2.5, costing 11,203 credits. It is not part of the comparison. The downloaded files are kept out of git
(`downloads/`, `clips/`).

## Limitations

One invented character and style; real games look different. The rating is subjective, which is why the page is
blind and has hidden repeats. With one rater the results are that person's judgement. Six storyboards give wide
confidence intervals. The API request fields are the ones the probe used; the ElevenLabs documentation could not be
read automatically, so other options (for example a starting image taken from a real game screenshot, which would be
the most useful test of all) are not used.
