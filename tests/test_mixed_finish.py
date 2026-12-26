"""Loops and whole 3-cycles hung together on a main path (experiments/mixed_finish, docs/mixed_finish.md)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "mixed_finish"))

pytest.importorskip("pysat")
pytest.importorskip("numba")

import mixed  # noqa: E402
import parts  # noqa: E402
import mixed_run  # noqa: E402
import satfin  # noqa: E402
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.kernel import tables  # noqa: E402
from superperm.routes import lay  # noqa: E402

STORED = [json.loads(x) for x in open(ROOT / "data" / "chain_parts" / "strings.jsonl")]


def test_a_whole_3_cycle_has_two_walks():
    ch, sets, masks = mixed.pool(7)
    assert len(sets) == 504 and all(len(w) == 2 for w in sets) and set(masks.sum(axis=1)) == {30}
    for a, b in sets:                                          # they leave every 1-cycle from another permutation
        assert not set(ch.items[a][1].tolist()) & set(ch.items[b][1].tolist())


def test_a_3_cycle_cannot_rescue_a_1_cycle():
    """Through each of its 1-cycles a whole 3-cycle contains two whole loops."""
    _, _, masks = mixed.pool(7)
    loops = np.zeros((840, 720), np.int64)
    np.put_along_axis(loops, np.asarray(tables(7).tc_cycles, np.int64), 1, axis=1)
    inside = masks.astype(np.int64) @ loops.T == 6             # which loops lie inside which 3-cycle
    assert set(inside.sum(axis=1)) == {10}
    for s in range(0, 504, 7):
        assert set(loops[inside[s]].sum(axis=0)[masks[s]]) == {2}


@pytest.mark.parametrize("d", STORED, ids=lambda d: d["kind"])
def test_the_stored_strings_are_answers(d):
    """The model accepts every stored string of 5,906 with two whole 3-cycles, and builds it again."""
    k = lay(d["main_path"], 7, 0)
    ch, sets, masks = mixed.pool(7)
    loops = json.loads(d["loops"]) if isinstance(d["loops"], str) else d["loops"]
    want = sorted(next(i for i, w in enumerate(sets) if ch.resolve(s) in w) for s in d["chain_starts"])
    hm, use, on, three, members = mixed.usable(k)
    model = mixed.Model(hm, on, [np.flatnonzero(masks[i]).tolist() for i in three], 2)
    keep = {int(np.flatnonzero(use == q)[0]) for q in loops}
    fixed = [model.used[three.index(i)] for i in want]
    fixed += [-(o + 1) for o in range(model.loops) if model.who[o] not in keep]
    r = mixed.solve(k, 2, 60, assume=fixed)
    assert r["result"] == "works" and r["loops"] == sorted(loops) and sorted(r["sets"]) == want
    built = [parts.build(d["main_path"], w, r["loops"]) for w in mixed.walks_that_fit(k, r["sets"])]
    assert d["string"] in built and all(is_superpermutation(s, 7) and len(s) == 5906 for s in built if s)


def test_counts_of_threes():
    assert [list(mixed_run.counts_of_threes(v, 15)) for v in (15, 16, 19, 20)] == [[], [1], [4], [5]]
    assert [list(mixed_run.counts_of_threes(v, 15)) for v in (21, 25)] == [[1, 6], [5, 10]]
    assert [list(mixed_run.counts_of_threes(v, 20)) for v in (19, 20, 21, 24, 25)] == [[], [], [1], [4], [5]]


def test_without_3_cycles_it_is_the_sat_finisher():
    """count = 0 is the problem of satfin.py: same verdict on main paths of value 15."""
    for text in ("6664666466646666[4321]6666466646664666", "466646664666466466646664664666466"):
        assert satfin.finish(text, "full", 60)["result"] == mixed.finish(text, 0, 60)["result"] == "dead"
