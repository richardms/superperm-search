"""Closed chains with rotational symmetry (docs/symmetric_chains.md): the lister, the orbit solver, the checks."""
import importlib
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "sym_chains"))
chains = importlib.import_module("chains")
decide = importlib.import_module("decide")
symforest = importlib.import_module("symforest")
verify_sym = importlib.import_module("verify_sym")

from superperm import routes as R  # noqa: E402
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.forest import settle  # noqa: E402

STRINGS = ROOT / "data" / "sym_chains" / "symmetric_strings.jsonl"


def distinct(r):
    """{(unit, k): value} with one unit for each closed chain, as decide.py counts them."""
    both, one = set(), {}
    for dig, jnt, m, v, k in zip(r["dig"], r["jnt"], r["len"], r["val"], r["k"]):
        seq = [(int(dig[i]), r["codes"][int(jnt[i])]) for i in range(int(m))]
        both.add((decide.turn(seq), int(k)))
        one[(min(decide.turn(seq), decide.turn(decide.mirrored(seq))), int(k))] = int(k) * int(v)
    return both, one


def test_lister_counts_with_the_two_old_joins():
    """Units of up to 20 rows, joins 321 and 4321: the 55 chains the first lister (11 December) found."""
    both, one = distinct(chains.enumerate_units("321,4321", 20, 5, 10, 99))
    assert len(both) == 55
    assert sorted((k, V) for (_, k), V in one.items()) == [(2, 10)] * 22 + [(3, 15)] * 8 + [(4, 20)] * 1


def test_every_listed_chain_closes_with_the_stated_value_and_symmetry():
    r = chains.enumerate_units("all4", 16, 5, 10, 99)
    both, one = distinct(r)
    assert len(both) == 6 and len(one) == 4
    for (seq, k), V in one.items():
        unit = R.unparse(list(seq))
        chain, why = symforest.setup(unit, k)
        assert why is None and chain["L"].closes and chain["L"].score == V
        back = R.unparse(decide.mirrored(list(seq)))
        assert R.lay(back * k, 7).score == V                     # the mirrored unit is the same chain read backwards


def test_first_test_agrees_with_the_exact_solver():
    r = chains.enumerate_units("all4", 18, 5, 10, 99)
    for dig, jnt, m, k, alive in zip(r["dig"], r["jnt"], r["len"], r["k"], r["alive"]):
        text = chains.unit_text(dig[:int(m)], jnt[:int(m)], r["codes"]) * int(k)
        result, _, nodes = settle(text, 7, cap=200_000)
        assert result != "works"
        assert bool(alive) == (not (result == "dead" and nodes == 0))


def test_symmetric_strings_at_six_symbols():
    """Two-fold and three-fold strings of the best known length but one, and a chain with no symmetric finish."""
    for unit, k, length in (("4", 2, 873), ("35", 3, 873), ("233", 2, 875)):
        result, w, facts = symforest.symmetric_string(unit, k, 100_000, 0, 6)
        assert result == "works" and len(w) == length == 873 - facts["V"] // 4
        assert is_superpermutation(w, 6)
        assert verify_sym.symmetry(w, k, 6) is not None
    assert symforest.symmetric_string("5", 4, 100_000, 0, 6)[0] == "dead"


def test_orbit_solver_agrees_with_cp_sat_on_the_whole_problem():
    pytest.importorskip("ortools")
    cp_route = importlib.import_module("cp_route")
    for unit, k in (("35", 3), ("4", 2), ("233", 2), ("123", 4), ("3355", 3), ("255", 4), ("5", 4)):
        chain, why = symforest.setup(unit, k, 6)
        assert why is None
        fast = symforest.solve(chain, 1_000_000)[0]
        slow = cp_route.cp_settle(unit * k, 6, 60, 1, symmetry=chain)[0]
        assert fast == slow and fast in ("works", "dead")


def test_cp_sat_agrees_with_settle():
    pytest.importorskip("ortools")
    cp_route = importlib.import_module("cp_route")
    for text in ("4", "55", "345", "4444", "5[312]5", "35353"):
        if R.lay(text, 6) is not None:
            assert cp_route.cp_settle(text, 6, 30, 1)[0] == settle(text, 6)[0]


def test_four_fold_5907():
    """The unit 66666[4321] four times: the main path of data/known/5907-jupiter.txt as a closed chain."""
    result, w, facts = symforest.symmetric_string("66666[4321]", 4, 300_000, 5)
    assert result == "works" and len(w) == 5907 and facts["V"] == 0 and facts["relabel"] == "2341567"
    assert is_superpermutation(w, 7)
    assert verify_sym.symmetry(w, 4, 7) == (1260, "2341567")


def test_stored_strings():
    seen = set()
    for line in open(STRINGS):
        rec = json.loads(line)
        length, closed, steps, repeats = verify_sym.check(rec)
        assert is_superpermutation(rec["string"], 7)
        assert length == 5908 - rec["V"] // 5 - (max(steps) - 3), rec["unit"]
        # the closed string has 5904 - V / 5 letters, and the unit's own relabelling moves it on by one unit
        assert closed == (5904 - rec["V"] // 5, max(steps), rec["relabel"]), rec["unit"]
        if repeats == 0:
            assert verify_sym.symmetry(rec["string"], rec["k"], 7) == (5040 // rec["k"], rec["relabel"])
        seen.add(rec["string"])
    assert len(seen) >= 56
