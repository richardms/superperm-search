"""Issue 82: the finisher on a clause-learning solver.  Skipped when PySAT is not installed."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "sat_finish"))

import satfin  # noqa: E402

RECORD = ("46663[213]65[213]46666[4321]6666466636666[4321]666646646666[4321]666646646666[4321]6666366646666"
          "[4321]66663[213]65[213]46664")
MIDDLE = "666466636666[4321]666646646666[4321]666646646666[4321]666636664666"


def test_a_record_main_path_is_finished():
    pytest.importorskip("numba")
    r = satfin.finish(RECORD, "full", 60)
    assert r["result"] == "works" and r["length"] == 5905


def test_the_middle_piece_is_dead_without_added_cuts():
    pytest.importorskip("numba")
    r = satfin.finish(MIDDLE, "full", 60)
    assert r["result"] == "dead" and r["cuts"] == 0


def test_middle_has_no_exact_cover_even_allowing_rings():
    pytest.importorskip("numba")
    from itertools import combinations
    from pysat.solvers import Solver

    hm, on, _ = satfin.full(MIDDLE)
    _, brings, _ = satfin.options(hm, on)
    covering = [[] for _ in on]
    for var, members in enumerate(brings, start=1):
        for c in members:
            covering[c].append(var)
    with Solver(name="cadical195") as solver:
        for c in np.flatnonzero(~on):
            solver.add_clause(covering[c])
            for a, b in combinations(covering[c], 2):
                solver.add_clause([-a, -b])
        assert solver.solve() is False


def test_rings_are_found_and_cut():
    # three loops in a ring, off the path: a b c / c d e / e f a, and the path holds x
    hm = np.array([[1, 2, 3], [3, 4, 5], [5, 6, 1]])
    on = np.array([True, False, False, False, False, False, False])
    clauses, hang, brings, who, _ = satfin.clauses(hm, on)
    chosen = [o for o in range(len(hang)) if (who[o], hang[o]) in ((0, 1), (1, 3), (2, 5))]
    # This disconnected cover satisfies every initial clause.
    positive = {o + 1 for o in chosen}
    assert all(any((abs(v) in positive) == (v > 0) for v in clause) for clause in clauses)
    cut = satfin.rings(chosen, hang, brings, on)
    assert sorted(map(sorted, cut)) == [[1, 2, 3, 4, 5, 6], [1, 3, 5]]
    result = satfin.sat_finish(hm, on, 10)
    assert result["result"] == "dead"
    assert result["cuts"] > 0 and result["solves"] > 1
    # the same three loops with one of them on the path: a tree
    hm2 = np.array([[0, 2, 3], [3, 4, 5], [5, 6, 1]])
    r = satfin.sat_finish(hm2, on, 10)
    assert r["result"] == "works" and r["chosen"] == [0, 1, 2]


def test_a_restart_skips_only_what_was_run_in_the_same_mode(tmp_path):
    from sat_list import to_do

    src, out = tmp_path / "in.jsonl", tmp_path / "out.jsonl"
    src.write_text("".join(json.dumps(dict(route=r)) + "\n" for r in ("666", "6666", "666", "66666")))
    assert to_do(src, out, "full") == ["666", "6666", "66666"]
    # no finish that is its own mirror image does not exclude the others
    out.write_text(json.dumps(dict(route="666", mode="pairs", result="dead")) + "\n"
                   + json.dumps(dict(route="6666", mode="full", result="dead")) + "\n")
    assert to_do(src, out, "full") == ["666", "66666"]
    assert to_do(src, out, "pairs") == ["6666", "66666"]


def test_stored_table():
    rows = [json.loads(x) for x in open(ROOT / "data" / "sat_finish" / "first_tests.jsonl")]
    assert len(rows) == 7 and all(r["sat_cuts"] == 0 for r in rows if r["sat_result"] == "dead")
