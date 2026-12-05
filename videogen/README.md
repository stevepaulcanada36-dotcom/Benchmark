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
python -m vgbench judge                    # LLM judge (Gemini, free tier) answers every rating task -> ratings/judge_<model>.csv
python -m vgbench serve --spot 15          # you rate just 15 of the same blind tasks, to check the judge
python -m vgbench serve --spot 15 --review # or review the judge: its answers are pre-set, you change what you disagree with (not blind)
python -m vgbench report                   # results/summary.md, metrics.csv, and judge-vs-you agreement
python -m vgbench spotpage                 # docs/spotcheck.html: your spot-check answers next to the judge's, task by task
python -m vgbench film                     # film/teaser.mp4: best-rated model per storyboard, shots in order (< 1 min)
```

**LLM judge instead of rating everything by hand.** `judge` sends each blind task (the same coded clips and the same
questions as the rating page, no model names) to a video-capable Gemini model at 4 frames per second and stores its
answers as if it were a rater. You then rate a small sample with `serve --spot 15`; the report's "Does the LLM judge
agree with you?" table shows, per question, how often you and the judge give the same answer, within one point, and
the weighted kappa. If agreement is good, trust the judge's tables; if not, the table shows where it goes wrong. The
judge also gets the hidden repeat tasks, so its own consistency is measured like a person's. Caveat: the judge is a
Google model and one of the video models is Google's (Gemini Omni Flash), so watch that model's row in the agreement.

**Reference frames from the real game** (`refs/`): screenshots of the live game (willowvale-animal-town.onrender.com)
taken on 28 Nov 2026: the town square by day and by night (fireflies and lit windows), a street with the player's
cottage, the cottage interior and the character picker (the fox in blue overalls). The game's real look is clean,
flat, isometric vector art, unlike the "hand-painted" style the first prompts asked for, so the next clips should
start from these frames (the web app's Start frame slot) with prompts that describe that look.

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

### Results, rated by the LLM judge (not by a person yet)

`results/summary.md` has every table. The judge was Gemini 3.5 Flash-Lite at 4 frames per second (free tier, about
10 minutes for all 66 tasks). A first run with a plain prompt gave almost everything a 5 (187 of 203 scale answers,
even when its own note named a garbled sign). That run is kept in `outputs/..._lenient-prompt.*`. The judge now has
to list every problem it sees before scoring with a fixed rubric (5 = no problem of that kind, 3 = a clearly visible
problem). That spreads the scores a little, but it is still generous: 229 of 308 answers are 5. A stronger model was
tried (gemini-3.5-flash, served as 3.6-flash): it took 282 s per clip on the free tier and still gave 4s with an empty
problem list, so it was not used.

| | Gemini Omni Flash 1.2 | Seedance 1 Pro | Veo 3.1 Lite |
|---|---|---|---|
| Requested text or numbers correct | 100% | 20% | 100% |
| Same art style across the 3 shots (1-5) | 5.00 | 3.75 | 4.75 |
| Story detail carries over | 75% | 50% | 62% |
| Clips usable in a 1-minute demo | 100% | 71% | 86% |

What the judge gets right matches a look at the frames: Seedance writes the festival sign as "LANTERN S" and
"113/0". All three models change the place between shots more than they change the character ("same place" is
3.5-3.75 for every model). Two warnings:
- The judge is a Google model and prefers Google's video model in every storyboard. Check the "Does the LLM judge
  agree with you?" table before trusting that.
- The judge runs at temperature 0 with a fixed seed, so its "rater consistency" on the hidden repeats is 100% by
  construction. It says nothing about its accuracy.

**The teaser** (`python -m vgbench film`, `film/teaser.mp4`, not in git) uses the judge's choice for each storyboard:
Gemini Omni Flash 1.2 for all four. That gives 12 shots, 48 s, 1280x720, with sound. The choice and the scores per
model are in `results/film_choice.csv`. The teaser shows the invented Mira character, not the real game's look, so it
is a mood piece. Clips started from the `refs/` screenshots are the next step.

**The narrated hackathon cut** (`python -m vgbench narrate`, `film/hackathon.mp4`, not in git). It uses the same 12
clips and spends no credits. The shots are reordered as a day in the game: morning, the three daily errands, the
habitat garden, nightfall, then the lantern festival and its fireworks. Every shot gets one spoken line, and every
line is a real feature of the Reddit version (the same three errands for everyone, streaks, a lantern for finishing
them, the subreddit's weekly goal, habitat wildlife, dark nights with fireflies). There is a spoken title card and an
end card ("New errands every day"). The captions are burned in with the voice's exact timing. The voice is Windows'
free built-in one (`narration:` in `config.yaml`). Each line starts 0.25 s after its cut and must end before the next
cut, and the voice track is built and checked on its own (`film/narration/voice.wav`). The clips' own sound was very
quiet (about -40 dB): it is lifted to a steady background level and ducked under the voice. The timing is in
`results/film_timeline.csv`. The caption moves to the top in the shot where the "11 / 30" sign sits at the bottom.

**Evaluating the finished videos** (`python -m vgbench filmcheck`, `results/film_eval.md`). It checks both cuts
automatically and with the judge, which watches and hears the whole video. The judge first writes down what the
narrator says, without being given the script, and scores the video only after that.

| | Teaser (clips' own sound) | Narrated hackathon cut |
|---|---|---|
| Length | 48.0 s | 54.5 s |
| Loudness (online video aims for about -14 to -16 LUFS) | -28.1 LUFS, too quiet | -17.2 LUFS |
| Lines spoken inside their own shot | n/a | 14 of 14 |
| Judge's transcript vs the script | n/a | 3% word error rate; lines heard a median 0.09 s from the plan |
| Judge: a Reddit user would know what the game is (1-5) | 3 | 5 |
| Judge: Reddity / Daily Content (1-5) | 3 / 4 | 5 / 5 |
| Judge: shows real gameplay | no | no |

Even with the stricter prompt, the judge gives the narrated cut 5 out of 5 on every question. Treat that as "no
problem it could find", not as proof the cut is perfect, and listen to it yourself. Both the judge and the hackathon
rules point to the same missing piece: real footage of the game being played.

## How sure are we? (uncertainty)

- **What each range rests on.** Every range is a 95% interval from resampling the **4 storyboards** (a storyboard's
  shots, repeats and ratings stay together). Four groups is very few, so the ranges are rough, and one storyboard more
  or less could move an estimate a lot.
- **No fake certainty.** For percentages the range shown is the wider of the storyboard bootstrap and a Wilson interval
  on the number of clips. So 5 of 5 text shots right shows as 100% (57-100%), not 100% (100-100%). In 9 of 47 cells
  the judge gave every clip the same score. Those ranges have no width, which reflects a uniform judge, not certainty.
- **Can two models be told apart?** `results/comparisons.csv` compares every pair of models on every metric, paired on
  the same storyboards. A difference counts only if its 95% range excludes zero and it rests on at least 3 shared
  storyboards. Only **3 of 46** comparisons pass:
  - Gemini Omni has more demo-usable clips than Seedance;
  - Gemini Omni follows the prompt better than Seedance;
  - Seedance keeps objects steadier than Veo.

  Text accuracy differs plainly in the frames, but its shots sit in only 2 storyboards, so it gets no verdict.
- **What no range covers:**
  - whether the LLM judge is right at all (reviewed by the author on 15 tasks, not blind: kept 49% of 73 scores, judge 0.70 points more generous; see `docs/spotcheck.html`);
  - its leniency;
  - a Google judge rating a Google model;
  - Veo rewriting prompts;
  - each prompt was generated only once.

## Reproduce

Everything except making the clips is free and runs from `videogen/` (`pip install -r ../requirements.txt`,
`GEMINI_API_KEY` in `../.env` for the judge):

```powershell
python -m vgbench plan                                   # prompts.csv + checklist.html (14 prompts per model)
#  make each clip in the ElevenLabs web app (4 s, 720p, 16:9, auto-improve off), then:
python -m vgbench import C:\path\to\clips --model veo-3.1-lite --no-seed
python -m vgbench auto; python -m vgbench rate; python -m vgbench judge
python -m vgbench report; python -m vgbench film; python -m vgbench narrate; python -m vgbench filmcheck
python ..\site\build.py                                 # the website section is built from results/
```

**Cost.** Making the clips is the only cost: 1,212-1,716 credits per 4 s clip, 58,458 credits for our 42 (measured,
`results/generation_log.csv`), plus the 11,203-credit Seedance 2.5 mistake. To redo the analysis without spending
anything, you need our clips. They are not in git (127 MB), and the ElevenLabs download links expired on 28 Nov 2026.
`results/clips_sha256.csv` gives the size and SHA-256 of every clip, so a shared copy can be checked byte for byte.
Without the clips, every table can still be rebuilt from the committed ratings (`ratings/`, `outputs/judge_*.jsonl`)
with `report`.

## Limitations

- **Only an LLM judge has rated.** It is generous, and it is a Google model rating a Google video model. The
  spot-check against a person has not been done yet.
- **Small.** 4 storyboards, 14 clips per model, one generation per prompt; the web app has no seed.
- **Not the real art.** An invented fox character in a "hand-painted" style, not the game's flat isometric vector
  art. Screenshots of the real game are in `refs/` for a start-frame run.
- **Prompt rewriting.** Veo 3.1 Lite's generation records show `enhance_prompt: true` even with auto-improve off.
- **Narration voice.** The narrated cut uses Windows' free built-in voice, and the judge's transcript is the only
  check of how clear it sounds.
- **No real gameplay.** Neither cut is gameplay footage, which the hackathon requires.
