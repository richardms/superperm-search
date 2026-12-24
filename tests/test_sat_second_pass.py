"""Issues 48, 70, 75, 82: the clause-learning finisher with minutes of time.  Only the solver replay needs PySAT."""
import collections
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "sat_finish"))

import satfin  # noqa: E402
from superperm.routes import lay, mirror  # noqa: E402

DATA = ROOT / "data" / "sat_finish"
CHAIN_15 = "6666364666466646666[4321]6666364666466646666"
CHAIN_10 = "44466646664466646664446664666446664666"


def test_both_two_fold_chains_are_dead_for_two_solvers():
    rows = [json.loads(x) for x in open(DATA / "two_fold_chains.jsonl")]
    assert collections.Counter((r["route"], r["solver"]) for r in rows) == {
        (CHAIN_15, "cadical195"): 1, (CHAIN_15, "glucose4"): 1, (CHAIN_10, "cadical195"): 1, (CHAIN_10, "glucose4"): 1}
    assert all(r["result"] == "dead" and r["mode"] == "full" and r["cuts"] == 0 and r["solves"] == 1 for r in rows)
    for text, value in ((CHAIN_15, 15), (CHAIN_10, 10)):
        L = lay(text, 7, 0)
        assert len(L.rows) == 38 and L.score == value and mirror(text) != text
    # Align the open path with the permutation immediately after the first four-letter join.
    chain = lay("364666466646666[4321]6666" * 2)
    cut = lay(CHAIN_15, start=chain.entries[15])
    assert chain.closes and chain.score == 10 and len(chain.cycles) == 210
    assert set(cut.cycles) == set(chain.cycles) and cut.forbidden == chain.forbidden
    assert lay(CHAIN_10).closes


def test_initial_formula_already_excludes_two_loop_rings():
    pytest.importorskip("numba")
    for text, expected in ((CHAIN_15, 1032), (CHAIN_10, 940)):
        hm, on, _ = satfin.full(text)
        clauses, hang, brings, _, _ = satfin.clauses(hm, on)
        # A pair bringing disjoint classes cannot conflict by exact coverage alone.
        rings = set()
        for clause in clauses:
            if len(clause) == 2 and max(clause) < 0:
                a, b = sorted(-v - 1 for v in clause)
                if set(brings[a]).isdisjoint(brings[b]):
                    assert hang[a] in brings[b] and hang[b] in brings[a]
                    rings.add((a, b))
        assert len(rings) == expected


def test_a_quick_proof_again():
    pytest.importorskip("numba")
    pytest.importorskip("pysat")
    # a mirror-symmetric main path of value 15 with 31 rows: no finish of any kind, proved in seconds
    text = "5666466646646664666466466646665"
    L = lay(text, 7, 0)
    assert L.score == 15 and len(L.rows) == 31 and mirror(text) == text
    r = satfin.finish(text, "full", 120)
    assert r["result"] == "dead" and r["cuts"] == 0
