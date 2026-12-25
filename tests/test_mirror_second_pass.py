"""Later passes of the mirror search (issue 70): the stored strings and verdicts."""
import collections
import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("ortools")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "structure_census"))
sys.path.insert(0, str(ROOT / "experiments" / "cross_finish"))

from structure import shared, walked  # noqa: E402
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.routes import build_string, lay, mirror  # noqa: E402

DATA = ROOT / "data" / "mirror_finish"
NEW = "666636[312]4664666446664664[312]636666"
SPELLED = "6666365[213]4664666446664664[132]5636666"


def strings():
    return [json.loads(x) for x in open(DATA / "strings_second_pass.jsonl")]


def test_every_string_is_checked_and_built_from_its_loops():
    for r in strings():
        w = r["string"]
        assert len(w) == r["length"] and is_superpermutation(w, 7)
        assert build_string(r["route"], r["loops"], 7, 0) == w
        assert lay(r["route"], 7).score == r["value"] == 5 * (5908 - r["length"])
        assert r["route"] == mirror(r["route"])


def test_the_new_main_path_of_5906():
    new = [r for r in strings() if r["length"] == 5906 and not r["known_before"]]
    assert collections.Counter(r["route"] for r in new) == {NEW: 3, SPELLED: 3}
    assert collections.Counter(r["found_by"] for r in new) == {"mirror search": 4, "flip": 2}
    assert sorted(r["apart"] for r in new) == [52, 52, 54, 54, 56, 56]          # far from every stored string
    assert all(r["mirror"] == (r["found_by"] == "mirror search") for r in new)
    X = np.array([walked(r["string"]) for r in new])
    apart = np.maximum(X.sum(1)[:, None], X.sum(1)[None, :]) - shared(X)
    assert sorted(set(apart.ravel().tolist())) == [0, 4, 8]                      # three structures
    by = {r["route"]: [i for i, q in enumerate(new) if q["route"] == r["route"]] for r in new}
    # the two spellings walk the same 2-cycles: every string of one is 0 apart from a string of the other
    assert all(apart[i, by[SPELLED]].min() == 0 for i in by[NEW])


def test_verdicts():
    v = [json.loads(x) for x in gzip.open(DATA / "verdicts_second_pass.jsonl.gz", "rt")]
    tally = collections.Counter((lay(r["route"], 7).score, len(r["never_hop"]), r["result"]) for r in v)
    assert (tally[(10, 0, "dead")], tally[(10, 0, "works")], tally[(10, 0, "open")]) == (68, 2, 69)
    assert tally[(10, 1, "dead")] == 9 and tally[(10, 1, "open")] == 0
    assert tally[(5, 2, "works")] >= 18 and tally[(5, 2, "dead")] >= 720


def test_strings_of_5907():
    s7 = [r for r in strings() if r["length"] == 5907]
    assert len(s7) >= 18 and not any(r["known_before"] for r in s7)
    assert all(len(r["never_hop"]) == 2 and r["mirror"] for r in s7)
    novel = [r for r in s7 if r["apart"] > 0]
    assert len(novel) == 11
    X = np.array([walked(r["string"]) for r in novel])
    size = X.sum(1)
    apart = np.maximum.outer(size, size) - shared(X)
    assert len(np.unique(apart, axis=0)) == 10


def test_combined_verdicts():
    def cases(name):
        result = {}
        with gzip.open(DATA / name, "rt") as f:
            for r in map(json.loads, f):
                key = r["route"], tuple(sorted(r["never_hop"]))
                assert key not in result
                result[key] = r
        return result

    first = cases("verdicts.jsonl.gz")
    later = cases("verdicts_second_pass.jsonl.gz")
    combined = collections.Counter()
    for key, r in later.items():
        old = first[key]["result"]
        assert old == "open" or old == r["result"]
    for key, r in first.items():
        if r["value"] in (5, 10):
            combined[r["value"], len(key[1]), later.get(key, r)["result"]] += 1
    assert combined == {
        (10, 0, "dead"): 3475, (10, 0, "works"): 3, (10, 0, "open"): 69,
        (10, 1, "dead"): 10627, (10, 1, "works"): 6, (10, 1, "open"): 8,
        (10, 2, "dead"): 2919, (10, 2, "works"): 1,
        (5, 2, "dead"): 24022, (5, 2, "works"): 45, (5, 2, "open"): 2364,
    }
