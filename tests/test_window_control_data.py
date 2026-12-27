"""Tests of the data of issue 189 (data/window_control): runs of the exact window move."""
from __future__ import annotations

import collections
import gzip
import json
import math
import random
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "window_control"
sys.path.insert(0, str(ROOT / "experiments" / "window_control"))

import window  # noqa: E402

ROWS = [json.loads(line) for line in gzip.open(DATA / "runs.jsonl.gz", "rt")]
SUMMARY = json.loads((DATA / "summary.json").read_text())
RECORD = ROOT / "data" / "n7_5905_rebuilt_from_teodorescu_kernel.txt"
SHORTEST = {4: 33, 5: 153, 6: 872}  # at seven symbols the shortest is not known


def holds_all(t: str, n: int) -> bool:
    return len(window.permutations_in(t, n)) == math.factorial(n)


def setname(r: dict) -> str:
    return "greedy" if r["seed"] is not None else r["source"][:-len(".txt")]


def lines(name: str) -> list:
    if name == "record_n7.txt":
        return ["".join(RECORD.read_text().split())]
    return ["".join(x.split()) for x in (DATA / name).read_text().splitlines() if x.strip()]


GREEDY = {}


def start_string(r: dict) -> str:
    if r["seed"] is None:
        return lines(r["source"])[r["index"]]
    key = (r["n"], r["seed"])
    have = GREEDY.setdefault(key, [random.Random(r["seed"]), []])
    while len(have[1]) <= r["index"]:
        have[1].append(window.greedy(r["n"], have[0]))
    return have[1][r["index"]]


def canon(s: str) -> str:
    out = []
    for t in (s, s[::-1]):
        m = {}
        out.append("".join(m.setdefault(c, str(len(m) + 1)) for c in t))
    return min(out)


def test_every_row_is_a_superpermutation_and_adds_up():
    assert ROWS
    for r in ROWS:
        s0 = start_string(r)
        assert len(s0) == r["start"] and holds_all(s0, r["n"])
        assert len(r["end_string"]) == r["end"] and holds_all(r["end_string"], r["n"])
        assert r["end"] <= r["start"] and (r["n"] == 7 or SHORTEST[r["n"]] <= r["end"])
        assert sum(r["gains"]) == r["start"] - r["end"] and r["gains"][-1] == 0 and r["passes"] == len(r["gains"])


def test_no_row_twice_and_one_setting_per_group():
    keys = [(setname(r), r["n"], r["w"], r["index"]) for r in ROWS]
    assert len(keys) == len(set(keys))
    by = collections.defaultdict(set)
    for r in ROWS:
        by[(setname(r), r["n"], r["w"])].add((r["step"], r["limit"]))
    assert all(len(v) == 1 for v in by.values())


def test_the_summary_agrees_with_the_rows():
    groups = collections.defaultdict(list)
    for r in ROWS:
        groups[(r["n"], setname(r), r["w"])].append(r)
    assert SUMMARY["shortest"] == {str(k): v for k, v in SHORTEST.items()} and SUMMARY["record_n7"] == 5905
    assert len(SUMMARY["groups"]) == len(groups)
    for g in SUMMARY["groups"]:
        rows = groups[(g["n"], g["set"], g["w"])]
        assert g["strings"] == len(rows) and g["step"] == rows[0]["step"] and g["limit"] == rows[0]["limit"]
        assert g["start"] == {str(k): v for k, v in collections.Counter(r["start"] for r in rows).items()}
        assert g["end"] == {str(k): v for k, v in collections.Counter(r["end"] for r in rows).items()}
        assert g["shortened"] == sum(r["end"] < r["start"] for r in rows)
        if g["n"] in SHORTEST:
            assert g["reached_shortest"] == sum(r["end"] == SHORTEST[g["n"]] for r in rows)
        else:
            assert g["reached_shortest"] is None
        assert g["timeout_attempts"] == sum(r["timeouts"] for r in rows)
        assert g["strings_with_timeout_attempts"] == sum(r["timeouts"] > 0 for r in rows)
        # Only a single-pass row or zero cumulative timeouts determines
        # the historical final count exactly. Never invent a final count.
        lower = [r["timeouts"] if r["passes"] == 1 else 0 for r in rows]
        upper = [min(r["timeouts"], (r["end"] + r["step"] - 1) // r["step"]) for r in rows]
        assert g["final_undecided_min"] == sum(lower)
        assert g["final_undecided_max"] == sum(upper)
        assert g["strings_with_final_undecided_min"] == sum(x > 0 for x in lower)
        assert g["strings_with_final_undecided_max"] == sum(x > 0 for x in upper)


def test_the_start_files():
    for name, n, length in (("near_n5_154.txt", 5, 154), ("near_n5_155.txt", 5, 155)):
        got = lines(name)
        assert len(got) == 10 and all(len(s) == length and holds_all(s, n) for s in got)
        assert len({canon(s) for s in got}) == len(got)
    six = lines("near_n6.txt")
    assert len(six[0]) == 873 and all(873 <= len(s) <= 880 and holds_all(s, 6) for s in six)
    assert len({canon(s) for s in six}) == len(six)
    assert len(lines("record_n7.txt")[0]) == 5905


def test_the_first_six_symbol_string_is_the_standard_873():
    sys.path.insert(0, str(ROOT))
    from superperm.constructions import recursive_superperm

    assert lines("near_n6.txt")[0] == recursive_superperm(6)


def test_rows_come_out_again():
    # rows that no time limit cut short come out the same on any machine; re-run a spread of the quick ones
    quick = [r for r in ROWS if r["timeouts"] == 0 and r["seconds"] <= 0.5 and r["n"] <= 6]
    picked = []
    for key in sorted({(r["n"], setname(r)) for r in quick}):
        some = [r for r in quick if (r["n"], setname(r)) == key]
        picked += some[:: max(1, len(some) // 3)][:3]
    assert len(picked) >= 10
    for r in picked:
        s, passes, gains, timeouts = window.sweep(start_string(r), r["w"], r["step"], r["limit"], all_lengths=False)
        assert (s, passes, gains, timeouts) == (r["end_string"], r["passes"], r["gains"], r["timeouts"]), r["index"]
