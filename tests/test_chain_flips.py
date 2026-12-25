"""Four-loop flips on the strings with closed chains and on the string that is no tree (issues 112 and 117)."""
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")
pytest.importorskip("ortools")

ROOT = Path(__file__).resolve().parents[1]
for sub in ("experiments/chain_parts", "experiments/sat_finish", "experiments/cross_finish"):
    if str(ROOT / sub) not in sys.path:
        sys.path.insert(0, str(ROOT / sub))

import chain_flips  # noqa: E402
from superperm.corpus import canonical, relabel_from_start  # noqa: E402
from superperm.evaluator import is_superpermutation  # noqa: E402

CHAINS = ROOT / "data" / "chain_parts"
RINGS = ROOT / "data" / "crossed_loops"


def _lines(path):
    return [json.loads(x) for x in path.read_text().splitlines()]


def test_flip_relatives_of_the_six_strings():
    recs = _lines(CHAINS / "strings.jsonl")
    tally, out = chain_flips.relatives(recs)
    # the two palindromes: with touching 3-cycles no flip applies, with floating ones two flips do
    assert [(t["kind"], t["finishes"], t["new_strings"]) for t in tally] == [
        ("touching", 1, 0), ("touching", 1, 0), ("floating", 4, 3), ("floating", 4, 3), ("touching", 1, 0),
        ("floating", 4, 3)]
    stored = _lines(CHAINS / "strings_flips.jsonl")
    assert [d["string"] for d in out] == [d["string"] for d in stored] and len(stored) == 7
    for d in stored:
        w = d["string"]
        assert len(w) == d["length"] == 5906 and is_superpermutation(w, 7)
        assert d["kind"] == "floating" and d["main_path"] == "666646646664466646646666"
        P = chain_flips.chain_root(d)
        assert P.string(d["loops"]) == w and P.tree(d["loops"]) is not None
        seed = recs[d["flipped_from"]]
        assert d["chain_starts"] == seed["chain_starts"]
        assert len(set(d["loops"]) - set(seed["loops"])) == d["loops_changed"] in (4, 8)
        assert len(d["loops"]) == len(seed["loops"])
    # thirteen classes in all: a string and its mirror image, renamed, count once
    assert len({canonical(d["string"]) for d in recs + stored}) == 13

    def symmetric(w):
        return relabel_from_start(w) == relabel_from_start(w[::-1])

    assert sum(symmetric(d["string"]) for d in recs) == 4
    for d in stored:
        seed = recs[d["flipped_from"]]
        assert symmetric(d["string"]) == (d["loops_changed"] == 8 and symmetric(seed["string"]))
    assert sum(symmetric(d["string"]) for d in stored) == 2


def test_a_floating_chain_is_brought_by_one_loop():
    rec = _lines(CHAINS / "strings.jsonl")[2]
    P = chain_flips.chain_root(rec)
    assert len(P.floats) == 2 and all(len(c) == 30 for c in P.floats)
    T = P.tree(rec["loops"])
    assert T is not None and len(T) == len(rec["loops"])
    for chain in P.floats:
        ties = [q for q, h in T.items() if h not in chain and set(P.members[q]) & chain]
        assert len(ties) == 1 and len(set(P.members[ties[0]]) & chain) == 1
    # without one loop, or with a loop on a 2-cycle that a chain leaves, it is no tree
    assert P.tree(rec["loops"][1:]) is None
    assert P.tree(rec["loops"][1:] + [min(P.barred)]) is None


def test_the_string_that_is_no_tree_does_not_flip():
    rec = _lines(RINGS / "strings_n7.jsonl")[0]
    P = chain_flips.RingRoot(rec["route"], rec["loops_met_twice"])
    rest = [q for q in rec["loops"] if q not in rec["loops_met_twice"]]
    assert P.string(rest) == rec["string"]
    assert len(chain_flips.close_flips(P, rest)) == 1
