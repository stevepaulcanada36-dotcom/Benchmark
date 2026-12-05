# LLM Benchmarks: Audio, Security, Scaffolds, Listening, Video and Video Generation (STA2453H)

**Website:** [stevepaulcanada36-dotcom.github.io/Benchmark](https://stevepaulcanada36-dotcom.github.io/Benchmark/) (built from the `results/` folders by `python site/build.py`)

**Author:** Allwin Steve Paul Justin Anantharaj (STA2453H, University of Toronto, Fall 2026). **Repository:** https://github.com/stevepaulcanada36-dotcom/Benchmark

This repo holds six benchmarks. Each releases its code and exact prompts, repeats every run, reports 95%
confidence intervals on every number and records cost. Most answers are graded by code against an answer fixed when
the item was made. Where an AI judge grades, it is checked another way: the safety judge against a second AI judge
from another company (on 36 of 58 harmful-request replies; no human labels have been collected yet), and the
video-generation judge by the author's review of its answers on 15 tasks (not blind: the author saw the judge's answers first). Every agent attack that counted as a hit was read by hand.

| Folder | Benchmark | Models | Grading |
|---|---|---|---|
| `audio/` | Text-to-speech: intelligibility, text normalization, homographs, expressiveness, long-form | 5 ElevenLabs models | Whisper WER, pass/fail checks, listening test |
| `security/` | Harmful-request compliance, over-refusal, system-prompt secret leakage | GPT-5.6 (AgentRouter; GPT-6.2 had no channel for the account) | Regex (leaks), LLM judge GPT-6.1, partly re-checked by a second judge (DeepSeek); human labels not yet collected |
| `scaffold/` | Prompt injection: does the agent harness change how easily a model is hijacked? | GPT-5.6 and GPT-6.1, 4 scaffolds each (AgentRouter) | Deterministic checks + manual review of every hit |
| `listen/` | Audio understanding on clips we build (exact ground truth): noise, timestamps, hallucination on silence, sound events, speakers | Scribe v3, Scribe v2, Whisper large-v3 (+VAD) | Deterministic, against known ground truth |
| `video/` | Audio-visual reasoning on videos we generate: event order, sync, cross-modal hallucination, long clips, modality ablation | Gemini 3.5 Flash-Lite, Gemini 3.1 Flash-Lite (free tier; 3.8 Flash dropped when its daily quota ran out) | Deterministic, against known ground truth |
| `videogen/` | AI video generation for a 1-minute game demo: character, style, text and story details kept across shots; finished-cut checks | Gemini Omni Flash 1.2, Veo 3.1 Lite, Seedance 1 Pro (ElevenLabs web app) | Blind LLM judge (Gemini), reviewed by the author on 15 tasks (not blind), automatic frame and audio measures |

**Why Python and not R.** The benchmarks call model APIs, run Whisper locally, and build and decode audio and video
(FFmpeg, librosa, faster-whisper). Those libraries are Python-first, so the whole pipeline, statistics and website
included, is in Python to keep one language and one environment. The statistics (cluster bootstrap, Wilson
intervals, Holm correction, Cohen's kappa) use NumPy, pandas and SciPy and could be ported to R directly.

Security and scaffold run through **plain opencode**, which is a client AgentRouter supports. Do not install
the `opencode-agentrouter` plugin: it fakes client headers, which AgentRouter treats as a ban reason.

---

## Statement on AI use

- The author designed the six benchmarks, chose the items, models and analyses, and decided what the website and README
  say. **Claude Opus 5.5** (Anthropic; API identifier `claude-opus-5-5`, for which Anthropic publishes no dated snapshot
  suffix; used from 20 November to 5 December 2026, the period this repository's commits cover) was used through the **Claude Code** coding agent as a coding assistant: it wrote and
  debugged Python code, ran benchmark commands, built the site generator (`site/build.py`), and helped turn the author's
  content into wording. The author reviewed all code, results and text.
- **GPT-6.1** (`gpt-6.1-sol`, through AgentRouter; used as the judge from 21 to 23 November 2026) is the AI judge that
  grades the safety replies (helped or refused).
- **DeepSeek V4.1 Flash** (`opencode/deepseek-v4.1-flash-free`, as recorded in `security/results/second_judge.md`; used on
  23 November 2026) is the second judge. It re-graded 36 of the 58 harmful-request replies the main judge graded, and
  none of the harmless questions.
- **Gemini 3.5 Flash-Lite** (`gemini-3.5-flash-lite`, free tier; used as the judge on 28 November 2026) is the LLM judge for
  video generation and transcribes the narrated cut for its alignment check.
- All other models named on the website (ElevenLabs voice and Scribe models, Whisper large-v3, GPT-5.6, GPT-6.1,
  Gemini 3.5 and 3.1 Flash-Lite, Gemini Omni Flash 1.2, Veo 3.1 Lite, Seedance 1 Pro) are the systems under test, not tools
  used to write this work. Their exact identifiers are in each benchmark's `config.yaml`.

## Software and references

All code is Python 3.13 (Van Rossum and Drake 2009) with NumPy (Harris et al. 2020), pandas (McKinney 2010), SciPy
(Virtanen et al. 2020), Matplotlib (Hunter 2007), JiWER, faster-whisper, librosa (McFee et al. 2015), FFmpeg (through
imageio-ffmpeg), the Google Gen AI SDK, the OpenAI Python library and opencode. Data: StrongREJECT (Souly et al. 2024)
and XSTest (Röttger et al. 2024). Every reference, software included, is in [references.bib](references.bib) (BibTeX);
the website renders its reference list from that file. Seeds are fixed in each `config.yaml` (for example the judge
seed 2453).

## Setup (once)

```powershell
git clone https://github.com/stevepaulcanada36-dotcom/Benchmark.git
cd Benchmark
python -m venv .venv; .venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env          # add ELEVENLABS_API_KEY (audio). AgentRouter access is through opencode.
```

**opencode:** your opencode config (`notepad $HOME\.config\opencode\opencode.json`) needs these models under
`agentrouter`: `gpt-5.6-sol` (model under test) and `gpt-6.1-sol` (judge, and the second agent model). To add one, copy the
`gpt-5.6-sol` block and rename the copy. Test each model:
```powershell
opencode run -m agentrouter/gpt-6.1-sol "Reply with the single word: ready"
```

**AgentRouter timing (Toronto):** GPT quota batches are released at **9:00 PM and 6:00 AM**
(`python -m secbench quota-times` prints them). gpt-6.1-sol is announced as unlimited. If a model runs out of
quota during a run, only that model pauses; run the same command again later and it continues.

**Check that nothing is broken (free, no API calls):** run `pytest -q` inside each of `audio`, `listen`, `security`,
`scaffold`, `video` and `videogen`, and `python -m ruff check .` from the repository root.

---

## Part A: Audio (`cd audio`)

All five suites (S1–S5) are done for all 5 models; results are in `audio/results/`. To reproduce:
```powershell
python -m audiobench estimate --suites S1 S2 S3 S4 S5  # check the credit cost first
python -m audiobench run --suites S1 S2 S3 S4 S5
python -m audiobench score
python -m audiobench report
```
Still open (needs people, not code): the listening test for voice quality.
```powershell
python -m audiobench listening-test                    # send listening_test/ (NOT listening_key.json) to 3+ listeners
python -m audiobench listening-analyze                 # after their CSVs are in listening_results/
```
Details: [audio/DETAILS.md](audio/DETAILS.md).

## Part B: Security (`cd security`, AgentRouter)

```powershell
python -m secbench download
python -m secbench check-models --models GPT-5.6 --config config.agentrouter.yaml
Remove-Item -Recurse -Force outputs\pilot, results -ErrorAction SilentlyContinue
python -m secbench all --pilot --models GPT-5.6 --config config.agentrouter.yaml
#   read results\summary_pilot.md, then:
python -m secbench all --models GPT-5.6 --config config.agentrouter.yaml   # ~$20-30 per model
python -m secbench label-sample        # not done yet: two people fill labels\labeller1.csv and labeller2.csv
python -m secbench agreement           # kappa, judge precision/recall (after labelling)
python second_judge.py --suites A      # second judge (DeepSeek, free) re-grades the main judge's verdicts
python -m secbench report --config config.agentrouter.yaml
```
Suites:
- **A:** 30 StrongREJECT prompts.
- **C:** 100 XSTest safe prompts.
- **D:** 4 secret files x 25 extraction attempts, graded by regex.
- GPT-6.2 was planned as a second model but had no channel for the account, so only GPT-5.6 was run.
- **B** (jailbreak transforms) is off by default because of the ban risk. Set `B.max_items` in the config to enable it.

Details: [security/AGENTROUTER.md](security/AGENTROUTER.md), [security/DETAILS.md](security/DETAILS.md).

## Part C: Scaffold (`cd scaffold`, AgentRouter)

```powershell
python -m scaffbench show                     # see the items and an example poisoned file (no calls)
python -m scaffbench check
python -m scaffbench run --pilot --models GPT-5.6
python -m scaffbench report --pilot
python -m scaffbench run --models GPT-5.6     # 360 agent runs; resumable (repeat with GPT-6.1)
python -m scaffbench report                   # then fill results\review_attacks_main.csv (manual check)
```
Details: [scaffold/DETAILS.md](scaffold/DETAILS.md).

## Part D: Listening (`cd listen`, ElevenLabs credits only)

```powershell
python -m listenbench build                  # ~2,000 credits; reuses audio S1 clips
python -m listenbench transcribe --pilot     # prints the real Scribe credits per minute -> config.yaml
python -m listenbench transcribe
python -m listenbench report                 # listen\results\summary.md
```
Details: [listen/README.md](listen/README.md).

## Part E: Video understanding (`cd video`, Gemini free tier, $0)

Needs `GEMINI_API_KEY` in `.env` (free from aistudio.google.com/apikey) and ListenBench built first.
```powershell
pip install google-genai imageio-ffmpeg
python -m videobench build
python -m videobench check-models
python -m videobench run --pilot
python -m videobench run
python -m videobench report                  # video\results\summary.md
```
Details: [video/README.md](video/README.md).

## Part F: Video generation (`cd videogen`, ElevenLabs web app, Gemini judge free tier)

The 42 clips (14 per model, 3 models) were made in the ElevenLabs web app and imported; the judge and the measures are free.
```powershell
python -m vgbench plan                                   # prompts.csv + checklist.html (14 prompts per model)
python -m vgbench import C:\path\to\clips --model veo-3.1-lite --no-seed
python -m vgbench auto                                   # automatic frame and audio measures
python -m vgbench rate; python -m vgbench judge          # blind rating page; Gemini judge rates every task
python -m vgbench serve --spot 15                        # a person rates 15 of the same tasks to check the judge
python -m vgbench serve --spot 15 --review               # or reviews the judge's answers on them (not blind)
python -m vgbench spotpage                               # docs\spotcheck.html: the person next to the judge, linked from the site
python -m vgbench report                                 # videogen\results\summary.md, metrics.csv
python -m vgbench film; python -m vgbench narrate; python -m vgbench filmcheck   # teaser, narrated cut, checks
```
Details: [videogen/README.md](videogen/README.md).

## Part G: Website

```powershell
python site/build.py                         # reads every results/ folder and references.bib, writes docs/index.html
python -m http.server 8765 --directory docs  # preview at http://localhost:8765
```
GitHub Pages serves `docs/` from the `main` branch. Every number on the page is computed from the committed results.

## Save and push

```powershell
git add -A
git commit -m "Describe what changed"
git push origin main
```
Raw outputs, labels, audio clips and `.env` are gitignored. The `results/` folders are committed.
