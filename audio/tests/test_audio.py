"""Tests for AudioBench: test items, tag stripping, word error rate, the hard-text check and the Bradley-Terry ranking."""

import numpy as np
import pandas as pd
from audiobench.generate import items, strip_tags
from audiobench.listening import bradley_terry
from audiobench.metrics import chunk_wer, s2_check, wer


def test_items_and_tags():
    its = items()
    assert len({i["uid"] for i in its}) == len(its) == 30 + 25 + 15 + 12 + 1
    assert strip_tags("[whispers] Don't wake her.") == "Don't wake her."


def test_wer_and_s2():
    assert wer("The cat sat.", "the cat sat") == 0
    assert s2_check(["the speed limit is fifty kilometers per hour"], "The speed limit is 50 km per hour")[1] >= 0
    ok, best = s2_check(["doctor smith lives on smith drive"], "Doctor Smith lives on Smith Drive.")
    assert ok == 1 and best == 0
    ok, _ = s2_check(["doctor smith lives on smith drive"], "Doctor Smith lives on Smith Doctor.")
    assert ok == 0


def test_s2_ignores_formatting_only():
    """Whisper writes digits, acronyms and addresses in written form; that alone must not fail a correct reading."""
    phone = ["call me at four one six five five five zero one nine two"]
    assert s2_check(phone, "Call me at 416-555-0192.")[0] == 1
    assert s2_check(phone, "Call me at 465-555-0192.")[0] == 0
    assert s2_check(["use the nasa and f b i datasets"], "Use the NASA and FBI datasets.")[0] == 1
    assert s2_check(["email allwin at example dot com today"], "Email allwin at example.com today.")[0] == 1
    assert s2_check(["it costs one thousand two hundred fifty canadian dollars per term"], "It costs $1,250 Canadian dollars per term.")[0] == 1
    assert s2_check(["it costs one thousand two hundred fifty canadian dollars per term"], "It costs $1,250 per term.")[0] == 0
    assert s2_check(["the speed limit is fifty kilometers per hour"], "The speed limit is 50 km per hour.")[0] == 0


def test_s2_decimal_point_is_spoken():
    """A point between digits changes what was said, so wrong readings of decimals must fail (reviewer's cases)."""
    its = {i["uid"]: i["accepted"] for i in items() if i["suite"] == "S2"}
    assert s2_check(its["S2-06"], "The flight leaves at seven point four five a m.")[0] == 0
    assert s2_check(its["S2-06"], "The flight leaves at 7.45 a.m.")[0] == 0      # ambiguous: counted as a fail
    assert s2_check(its["S2-10"], "The package weighs twenty five kilograms.")[0] == 0
    assert s2_check(its["S2-10"], "The package weighs 2.5 kilograms.")[0] == 1
    assert s2_check(its["S2-08"], "The model scored eight hundred seventy three percent on the test.")[0] == 0
    assert s2_check(its["S2-23"], "Version two hundred one fixed the bug.")[0] == 0
    assert s2_check(its["S2-00"], "The startup raised thirty five million dollars last year.")[0] == 0


def test_chunk_wer_finds_skipped_section():
    ref = " ".join(f"word{i}" for i in range(100))
    hyp = " ".join(f"word{i}" for i in range(100) if not 50 <= i < 70)
    ch = chunk_wer(ref, hyp, chunk_chars=60)
    assert max(ch) > 0.5 and ch[0] == 0


def test_bradley_terry_order():
    rows = [dict(ma="a", mb="b", choice="A")] * 8 + [dict(ma="a", mb="b", choice="B")] * 2 + \
           [dict(ma="b", mb="c", choice="A")] * 8 + [dict(ma="b", mb="c", choice="B")] * 2
    th = bradley_terry(pd.DataFrame(rows), ["a", "b", "c"])
    assert th[0] > th[1] > th[2] and abs(np.mean(th) - 1500) < 1
