"""Command-line entry point for VideoGenBench:  python -m vgbench <command>  (plan, import, auto, rate, serve, judge, report, spotpage, film, narrate, filmcheck)."""

import argparse

from . import auto, core, film, judge, narrate, rate, report


def main():
    ap = argparse.ArgumentParser(prog="vgbench", description="VideoGenBench: consistency of AI-generated video for a short game demo")
    ap.add_argument("command", choices=["plan", "generate", "import", "auto", "rate", "serve", "judge", "report", "spotpage", "film", "narrate", "filmcheck"])
    ap.add_argument("folder", nargs="?", help="for import: folder of .mp4 files named as in prompts.csv")
    ap.add_argument("--model", help="for import: model name from config.yaml")
    ap.add_argument("--models", nargs="*", help="for generate: limit to these model names")
    ap.add_argument("--no-seed", action="store_true", help="for import: the web app had no seed box")
    ap.add_argument("--yes", "-y", action="store_true")
    ap.add_argument("--judge-model", help="for judge: Gemini model id (default: judge.model in config.yaml)")
    ap.add_argument("--spot", type=int, help="for serve: show only this many tasks, to check the judge against you")
    ap.add_argument("--review", action="store_true", help="for serve: open the review page, with the judge's answers already set")
    a = ap.parse_args()
    cfg = core.load_config()
    if a.command == "plan":
        core.plan(cfg)
    elif a.command == "generate":
        core.generate(cfg, a.models, a.yes)
    elif a.command == "import":
        if not a.folder or not a.model:
            raise SystemExit("Usage: python -m vgbench import <folder> --model <name from config.yaml>")
        core.import_clips(cfg, a.folder, a.model, a.no_seed)
    elif a.command == "auto":
        auto.run(cfg)
    elif a.command == "rate":
        rate.build(cfg)
    elif a.command == "serve":
        rate.serve(spot=a.spot, review=a.review)
    elif a.command == "judge":
        judge.run(a.judge_model)
    elif a.command == "report":
        report.report()
    elif a.command == "spotpage":
        from . import spotpage
        spotpage.build()
    elif a.command == "film":
        film.build()
    elif a.command == "narrate":
        narrate.build()
    elif a.command == "filmcheck":
        from . import filmcheck
        filmcheck.run()


if __name__ == "__main__":
    main()
