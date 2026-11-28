"""Runs the whole pipeline for free: fake clips, automatic measures, the rating page, simulated ratings, the report.
Everything is written to a temp folder; nothing here touches real clips or real ratings."""
import csv
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))


def run(tmp, *args):
    env = dict(os.environ, VG_FAKE="1", VG_WORK=str(tmp), PYTHONIOENCODING="utf-8")
    p = subprocess.run([sys.executable, "-m", "vgbench", *args], cwd=HERE, env=env, capture_output=True, text=True)
    assert p.returncode == 0, p.stderr + p.stdout
    return p.stdout


def test_pipeline(tmp_path):
    import yaml
    cfg = yaml.safe_load(open(HERE / "config.yaml", encoding="utf-8"))
    for k in ("storyboards", "repeat_on", "web_app", "control"):    # the test runs the full 32-clip design
        cfg.pop(k, None)
    cfg["models"] = [{"name": "veo-3.1-fast", "model_id": "veo-3.1-fast-generate-001"}]
    yaml.safe_dump(cfg, open(tmp_path / "config.yaml", "w", encoding="utf-8"))
    assert "32 clips per model" in run(tmp_path, "plan")
    assert "Copy prompt" in (tmp_path / "checklist.html").read_text(encoding="utf-8")
    run(tmp_path, "generate", "--yes")
    assert len(list((tmp_path / "clips").rglob("*.mp4"))) == 32
    # the web-app path: re-import the same files as if downloaded by hand, without seeds
    dl = tmp_path / "downloads"
    shutil.copytree(tmp_path / "clips" / "veo-3.1-fast", dl)
    assert "Imported 32" in run(tmp_path, "import", str(dl), "--model", "veo-3.1-fast", "--no-seed")
    run(tmp_path, "auto")
    auto = list(csv.DictReader(open(tmp_path / "results/auto.csv", encoding="utf-8")))
    sb1 = next(r for r in auto if r["cid"] == "SB1-1")
    assert float(sb1["repeat_diff"]) == 0.0          # same prompt + seed -> identical fake clip
    out = run(tmp_path, "rate")
    assert "storyboard" in out
    page = (tmp_path / "rating/index.html").read_text(encoding="utf-8")
    tasks = json.loads(re.search(r"const T=(\[.*?\]),Q=", page, re.S).group(1))
    assert "veo" not in json.dumps(tasks)            # blind: no model name in the page
    # simulated ratings, only to exercise the report
    cols = ["rater", "task", "type", "identity", "objects", "motion", "realism", "prompt", "text", "sound", "demo",
            "character", "style", "place", "state", "story", "similar", "note"]
    (tmp_path / "ratings").mkdir()
    with open(tmp_path / "ratings/sim.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for k, t in enumerate(tasks):
            v = str(1 + k % 5)
            w.writerow(["sim", t["id"], t["type"], v, v, v, v, v, "yes", v, "yes" if k % 2 else "no",
                        v, v, v, "partly", v, "nearly identical", ""])
    assert "Wrote" in run(tmp_path, "judge")             # fake judge answers every task
    run(tmp_path, "report")
    s = (tmp_path / "results/summary.md").read_text(encoding="utf-8")
    assert "Realistic wildlife movement" in s
    assert "Across the three shots" in s and "Rater consistency" in s and "Spearman" in s
    assert "seeds could not be set" in s
    assert "Does the LLM judge agree with you?" in s and (tmp_path / "results/judge_agreement.csv").exists()
    assert "teaser.mp4" in run(tmp_path, "film")
    assert (tmp_path / "film/teaser.mp4").stat().st_size > 10000
    assert "hackathon.mp4" in run(tmp_path, "narrate")       # fake voice (tones) in tests
    assert (tmp_path / "film/hackathon.mp4").stat().st_size > 10000
    assert "film_eval.md" in run(tmp_path, "filmcheck")
    e = (tmp_path / "results/film_eval.md").read_text(encoding="utf-8")
    assert "lines are spoken entirely inside their own shot" in e and "Delightful UX" in e


def test_small_web_app_plan():
    from vgbench.items import clips
    cfg = dict(seed=1, storyboards=["SB1", "SB2", "SB4", "SB6"], repeat_on=["SB1", "SB2"], web_app=True, control=False)
    ids = [c["cid"] for c in clips(cfg)]
    assert len(ids) == 14 and "SB1-1r" in ids and "SB1-1s" not in ids and not any(i.startswith("C1") for i in ids)
