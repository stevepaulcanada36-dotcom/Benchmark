"""Narrated hackathon video from the clips already generated (no new generation, no credits).

The shots come from the models chosen in results/film_choice.csv (run `film` first). They are put in the order a day
in the game goes (errands, garden, nightfall, the lantern festival) with one narration line per shot. Every line
starts with its shot and must end before the shot ends, so the voice always talks about what is on screen. Lines are
spoken by a free offline voice (Windows' built-in speech, set in config.yaml under narration), burned in as captions
with the same timing (most feed videos autoplay muted), and mixed over the clips' own sound, which is lifted to an
audible level and ducked under the voice.

Writes film/hackathon.mp4 (not in git) and results/film_timeline.csv (when each line is spoken).
"""
import csv
import re
import shutil
import subprocess
import wave

import imageio_ffmpeg
import pandas as pd

from .core import FAKE, WORK, clip_path, load_config

SHOT = 4.0          # every clip is cut to 4 s
LEAD = 0.25         # the voice starts this long after the cut
TAIL = 0.15         # and must stop this long before the next cut
TITLE, END = 2.5, 4.0
VOICE_DB, AMBIENCE_DB = -17.0, -30.0   # mean levels: voice clearly on top of the clips' own sound

# (shot, line). Every claim is a real feature of the Reddit version (see the game's reddit/README.md).
SCRIPT = [
    ("SB6-1", "Welcome to Willowvale, a cozy town inside Reddit."),
    ("SB4-1", "Every day, everyone gets the same three errands."),
    ("SB4-2", "Water the garden, help your neighbours,"),
    ("SB4-3", "and keep your daily streak alive."),
    ("SB2-1", "Build a habitat garden, and wildlife moves in."),
    ("SB2-2", "Ducks paddle, and songbirds stop to bathe."),
    ("SB2-3", "At dusk, a hedgehog snuffles out of the log pile."),
    ("SB6-2", "As the sun goes down, the town lights up."),
    ("SB6-3", "Nights are dark and full of fireflies."),
    ("SB1-1", "Finish your errands, and you earn a lantern."),
    ("SB1-2", "Release it with the whole subreddit."),
    ("SB1-3", "Hit the weekly goal, and fireworks fill the sky."),
]
TITLE_TEXT = ("Willowvale: Animal Town", "a cozy daily game on Reddit")
END_TEXT = ("New errands every day", "Play Willowvale on Reddit")
TITLE_LINE = "Willowvale: Animal Town."
END_LINE = "New errands every day. See you tomorrow."
CAPTION_TOP = {"SB1-2"}   # shots whose key detail (the 11 / 30 sign) sits at the bottom
FONT = "C\\:/Windows/Fonts/segoeui.ttf"
FONT_B = "C\\:/Windows/Fonts/segoeuib.ttf"


def ff():
    return imageio_ffmpeg.get_ffmpeg_exe()


def speak(lines, out_dir, voice, rate):
    """One WAV per line with Windows' offline speech (System.Speech). In tests (VG_FAKE) a tone stands in."""
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = [out_dir / f"line{k:02d}.wav" for k in range(len(lines))]
    if FAKE or not shutil.which("powershell"):
        for p, t in zip(paths, lines):
            subprocess.run([ff(), "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                            f"sine=frequency=440:duration={min(3.0, 0.3 * len(t.split()))}", str(p)], check=True)
        return paths
    for k, t in enumerate(lines):
        (out_dir / f"line{k:02d}.txt").write_text(t, encoding="utf-8")
    ps = (f"Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
          f"$s.SelectVoice('{voice}'); $s.Rate = {int(rate)}; "
          f"Get-ChildItem '{out_dir}' -Filter line*.txt | ForEach-Object {{ "
          f"$s.SetOutputToWaveFile(($_.FullName -replace '\\.txt$', '.wav')); "
          f"$s.Speak([IO.File]::ReadAllText($_.FullName)); $s.SetOutputToNull() }}")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
    return paths


def seconds(p):
    with wave.open(str(p)) as w:
        return w.getnframes() / w.getframerate()


def mean_db(f, start=None, dur=None):
    """Mean volume in dB (ffmpeg volumedetect); None when there is no sound track."""
    cut = (["-ss", str(start)] if start is not None else []) + (["-t", str(dur)] if dur else [])
    err = subprocess.run([ff(), "-hide_banner", *cut, "-i", str(f), "-vn", "-af", "volumedetect", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    m = re.search(r"mean_volume: (-?[\d.]+) dB", err)
    return float(m.group(1)) if m else None


def has_audio(f):
    return "Audio:" in subprocess.run([ff(), "-hide_banner", "-i", str(f)], capture_output=True, text=True).stderr


def build():
    cfg = load_config()
    nc = cfg.get("narration", {})
    choice_p = WORK / "results" / "film_choice.csv"
    if not choice_p.exists():
        raise SystemExit("Run `python -m vgbench film` first: it picks the model for each storyboard.")
    pick = dict(pd.read_csv(choice_p)[["sb", "model"]].values)
    script = [(cid, line) for cid, line in SCRIPT if cid.split("-")[0] in pick and clip_path(pick[cid.split("-")[0]], cid).exists()]
    if not script:
        raise SystemExit("None of the narrated shots exist.")
    work = WORK / "film" / "narration"
    if work.exists():   # empty it (not remove: a shell sitting in the folder would block that on Windows)
        for old in work.iterdir():
            old.unlink()
    texts = [TITLE_LINE] + [line for _, line in script] + [END_LINE]
    wavs = speak(texts, work, nc.get("voice", "Microsoft Zira Desktop"), nc.get("rate", 0))

    # timeline: title card, one shot per line, end card
    d_title = seconds(wavs[0])
    title_tempo = max(1.0, d_title / (TITLE - 0.65))
    rows = [dict(n=1, shot="title card", model="", line=TITLE_LINE, shot_start=0.0, shot_end=TITLE, voice_start=0.5,
                 voice_seconds=round(d_title, 3), tempo=round(title_tempo, 3), voice_end=round(0.5 + d_title / title_tempo, 3))]
    t = TITLE
    for k, ((cid, line), w) in enumerate(zip(script, wavs[1:]), start=1):
        d = seconds(w)
        room = SHOT - LEAD - TAIL
        tempo = max(1.0, d / room)
        rows.append(dict(n=k + 1, shot=cid, model=pick[cid.split("-")[0]], line=line, shot_start=round(t, 3),
                         shot_end=round(t + SHOT, 3), voice_start=round(t + LEAD, 3), voice_seconds=round(d, 3),
                         tempo=round(tempo, 3), voice_end=round(t + LEAD + d / tempo, 3)))
        t += SHOT
    d_end = seconds(wavs[-1])
    end_tempo = max(1.0, d_end / (END - 0.6))
    rows.append(dict(n=len(rows) + 1, shot="end card", model="", line=END_LINE, shot_start=round(t, 3), shot_end=round(t + END, 3),
                     voice_start=round(t + 0.3, 3), voice_seconds=round(d_end, 3), tempo=round(end_tempo, 3),
                     voice_end=round(t + 0.3 + d_end / end_tempo, 3)))
    total = t + END

    shots = [clip_path(r["model"], r["shot"]) for r in rows[1:-1]]
    first, last = shots[0], shots[-1]
    args = ["-loop", "1", "-t", str(TITLE), "-framerate", "24", "-i", str(first_frame(first, work, "first.png", 0.5)),
            "-loop", "1", "-t", str(END), "-framerate", "24", "-i", str(first_frame(last, work, "last.png", 3.5))]
    for f in shots:
        args += ["-i", str(f)]
    voice_in = len(shots) + 2
    args += ["-i", str(voice_track(rows, wavs, work, total))]
    args += ["-i", str(first), "-i", str(last)]   # their sound continues, quietly, under the title and end cards
    for k, line in enumerate(texts):
        (work / f"cap{k:02d}.txt").write_text(line, encoding="utf-8")
    for k, (a, b) in enumerate([TITLE_TEXT, END_TEXT]):
        (work / f"card{k}a.txt").write_text(a, encoding="utf-8")
        (work / f"card{k}b.txt").write_text(b, encoding="utf-8")

    norm = "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,fps=24,format=yuv420p,setsar=1"
    card = lambda i, k: (f"[{i}:v]{norm},boxblur=12:2,eq=brightness=-0.12,"
                         f"drawtext=fontfile='{FONT_B}':textfile=card{k}a.txt:fontsize=64:fontcolor=white:x=(w-tw)/2:y=h/2-80:shadowcolor=black@0.6:shadowx=2:shadowy=2,"
                         f"drawtext=fontfile='{FONT}':textfile=card{k}b.txt:fontsize=38:fontcolor=white:x=(w-tw)/2:y=h/2+10:shadowcolor=black@0.6:shadowx=2:shadowy=2")
    f = [card(0, 0) + f",trim=duration={TITLE},setpts=PTS-STARTPTS[vt]",
         card(1, 1) + f",trim=duration={END},setpts=PTS-STARTPTS[ve]"]
    for k in range(len(shots)):
        i = k + 2
        f.append(f"[{i}:v]{norm},trim=duration={SHOT},setpts=PTS-STARTPTS[v{k}]")
        level = mean_db(shots[k], 0, SHOT) if has_audio(shots[k]) else None
        if level is not None and level > -80:
            # the clips' own sound is very quiet (about -40 dB): lift each to the same background level, fixed gain
            gain = min(30.0, AMBIENCE_DB - level)
            f.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=duration={SHOT},asetpts=PTS-STARTPTS,"
                     f"volume={gain:.1f}dB[a{k}]")
        else:
            f.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={SHOT}[a{k}]")
    for tag, i, src, dur in (("at", voice_in + 1, first, TITLE), ("ae", voice_in + 2, last, END)):
        level = mean_db(src, 0, SHOT) if has_audio(src) else None
        if level is not None and level > -80:
            gain = min(30.0, AMBIENCE_DB - 4 - level)
            f.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,aloop=loop=1:size=192000,atrim=duration={dur},"
                     f"asetpts=PTS-STARTPTS,volume={gain:.1f}dB[{tag}]")
        else:
            f.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={dur}[{tag}]")
    f.append("[vt]" + "".join(f"[v{k}]" for k in range(len(shots))) + f"[ve]concat=n={len(shots) + 2}:v=1:a=0[vcat]")
    f.append("[at]" + "".join(f"[a{k}]" for k in range(len(shots))) + f"[ae]concat=n={len(shots) + 2}:v=0:a=1[amb]")
    # captions, timed exactly like the voice
    cap = "[vcat]"
    for k, r in enumerate(rows):
        if r["shot"].endswith("card"):
            continue   # the card already shows the words
        y = "60" if r["shot"] in CAPTION_TOP else "h-110"
        cap += (f"drawtext=fontfile='{FONT_B}':textfile=cap{k:02d}.txt:fontsize=40:fontcolor=white:x=(w-tw)/2:y={y}:"
                f"box=1:boxcolor=black@0.55:boxborderw=14:enable='between(t,{r['voice_start']},{r['voice_end'] + 0.25})',")
    f.append(cap + f"fade=t=in:st=0:d=0.6,fade=t=out:st={total - 0.8}:d=0.8[v]")
    f.append(f"[{voice_in}:a]asplit=2[vox][key]")
    f.append("[amb][key]sidechaincompress=threshold=0.03:ratio=8:attack=15:release=350[duck]")
    f.append(f"[duck][vox]amix=inputs=2:normalize=0,alimiter=limit=0.9,afade=t=in:d=0.6,afade=t=out:st={total - 0.8}:d=0.8[a]")
    (work / "graph.txt").write_text(";\n".join(f), encoding="utf-8")
    out = WORK / "film" / "hackathon.mp4"
    enc = ["-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "20", "-preset", "medium", "-c:a", "aac", "-b:a", "192k",
           "-ar", "48000", "-movflags", "+faststart", "-t", str(total), str(out.resolve())]
    # "-/filter_complex FILE" needs FFmpeg 7.1 or later; older builds only know "-filter_complex_script FILE".
    r = subprocess.run([ff(), "-loglevel", "error", "-y", *args, "-/filter_complex", "graph.txt", *enc], cwd=work)
    if r.returncode != 0:
        subprocess.run([ff(), "-loglevel", "error", "-y", *args, "-filter_complex_script", "graph.txt", *enc], check=True, cwd=work)
    (WORK / "results").mkdir(exist_ok=True)
    with open(WORK / "results" / "film_timeline.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    sped = [r["tempo"] for r in rows if r["tempo"] > 1.0]
    note = f", {len(sped)} sped up to fit (at most x{max(sped):.2f})" if sped else ""
    print(f"Wrote {out.relative_to(WORK.parent)}: {total:.1f} s, {len(script)} shots, {len(rows)} narration lines{note}."
          " Timing in results/film_timeline.csv.")


def voice_track(rows, wavs, work, total):
    """All narration lines on one track: each placed at its start time, sped up only if it would overrun its shot,
    then brought to the voice level. Built on its own so it can be checked (and heard) by itself: film/narration/voice.wav."""
    args, f = [], []
    for k, (r, w) in enumerate(zip(rows, wavs)):
        args += ["-i", str(w)]
        tempo = f"atempo={r['tempo']}," if r["tempo"] > 1.0 else ""
        ms = int(r["voice_start"] * 1000)
        f.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,{tempo}adelay={ms}|{ms}[n{k}]")
    level = sum(mean_db(w) for w in wavs) / len(wavs)
    f.append("".join(f"[n{k}]" for k in range(len(rows))) + f"amix=inputs={len(rows)}:normalize=0:duration=longest,"
             f"apad=whole_dur={total},volume={VOICE_DB - level:.1f}dB[o]")
    out = work / "voice.wav"
    subprocess.run([ff(), "-loglevel", "error", "-y", *args, "-filter_complex", ";".join(f), "-map", "[o]", "-t", str(total), str(out)], check=True)
    return out


def first_frame(video, work, name, at):
    p = work / name
    subprocess.run([ff(), "-loglevel", "error", "-y", "-ss", str(at), "-i", str(video), "-frames:v", "1", str(p)], check=True)
    return p
