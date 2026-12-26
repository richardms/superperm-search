"""The stored verdicts of issue 126 (data/mixed_finish, docs/mixed_finish.md): files, counts and a few re-runs."""
from __future__ import annotations

import collections
import gzip
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")
pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "mixed_finish"))

import mixed  # noqa: E402
from superperm.routes import lay, mirror, parse  # noqa: E402

DATA = ROOT / "data" / "mixed_finish"
COUNTS = json.loads((DATA / "counts.json").read_text())
MAIN = ["main_paths_5904", "main_paths_5905", "palindromes", "turning_rings", "stretch_replaced", "joined_anew"]


def cases(key):
    with gzip.open(DATA / COUNTS[key]["file"], "rt") as fh:
        return [json.loads(x) for x in fh]


@pytest.mark.parametrize("key", MAIN + ["closed_chains_only"])
def test_files_hold_the_counted_cases(key):
    L = cases(key)
    c = COUNTS[key]
    assert len(L) == c["cases"]
    if key == "closed_chains_only":
        tally = collections.Counter((d["size"], d["total"], d["count"], d["result"]) for d in L)
    else:
        tally = collections.Counter((d["value"], d["count"], d["result"]) for d in L)
    assert sorted([*k, n] for k, n in tally.items()) == sorted(c["results"])


@pytest.mark.parametrize("key", MAIN)
def test_main_paths_have_their_value_and_t_at_least_15(key):
    for d in cases(key)[:: max(1, COUNTS[key]["cases"] // 300)]:
        assert int(lay(d["route"], 7, 0).score) == d["value"]
        assert d["value"] - d["count"] in (15, 20) and d["count"] % 5 == d["value"] % 5


def test_palindrome_centres_and_case_counts():
    paths = collections.defaultdict(set)
    for d in cases("palindromes"):
        text = d["route"]
        assert text == mirror(text)
        rows = parse(text)
        for i, (length, join) in enumerate(rows):
            assert join in ("", "321", "4321")
            assert length in (6, 4, 3) or (length == 2 and 2 * i + 1 == len(rows))
        level = d["value"] - d["count"]
        assert level not in paths[text]
        paths[text].add(level)
    assert len(paths) == 9803
    extra = [levels for t, levels in paths.items() if any(n == 2 for n, _ in parse(t))]
    assert collections.Counter(map(frozenset, extra)) == {frozenset([15]): 533, frozenset([15, 20]): 14}


def test_nothing_works_but_the_re_readings():
    for key in MAIN:
        for d in cases(key):
            assert d["result"] != "works" or (key == "stretch_replaced" and d["value"] == 15 and d["count"] == 0)
    assert sum(d["result"] == "works" for d in cases("stretch_replaced")) == 91


def test_the_twelve_open_cases_of_5905():
    L = [d for d in cases("main_paths_5905") if d["result"] == "open"]
    assert len(L) == 12 and {(d["value"], d["count"]) for d in L} == {(16, 1)}
    assert all(d["seconds"] == 300 and 30 <= d["rows"] <= 40 for d in L)
    assert all(d["route"] <= mirror(d["route"]) for d in L)


def test_a_few_verdicts_again():
    # the fastest dead cases of the 5,904 list, decided again
    L = [d for d in cases("main_paths_5904") if d["rows"] == 58][:3]
    assert len(L) == 3
    for d in L:
        r = mixed.finish(d["route"], d["count"], 30.0)
        assert r["result"] == "dead"
