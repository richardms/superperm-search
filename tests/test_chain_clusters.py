"""Sets of closed chains with no main path (experiments/chain_parts/clusters.py, issues 112 and 126)."""
import itertools
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments" / "chain_parts")]

import beside  # noqa: E402
import clusters  # noqa: E402
import numpy as np  # noqa: E402
from superperm.routes import lay, mirror  # noqa: E402

# the 16-row chain (value 8) and six chains of value 7
FEW = ["4666466646664666", "346664666466646636666", "363666466646646664666", "364666466646664636666",
       "44644666466646646664666", "44664664664466646664666", "44664664666466644664666"]


@pytest.fixture(scope="module")
def few():
    """so few chains that every pair can be looked at"""
    T = clusters.Types(7, FEW)
    assert [d["chain"] for d in T.chains] == FEW
    return T


def walk(T, i, q):
    text = T.chains[i]["chain"]
    return lay(mirror(text) if q >= 5040 else text, 7, q % 5040)


def test_placements_are_the_different_laid_chains(few):
    for i in (0, 1):
        sets = {frozenset(int(c) for c in walk(few, i, q).cycles) for q in range(10080)}
        assert len(sets) == len(few.starts[i])
        assert sets == {frozenset(few.where(i, int(q)).tolist()) for q in few.starts[i]}


def test_fits_and_first_test_agree_with_the_reference(few):
    """every pair of one first chain, against sets of 1-cycles and beside.problem"""
    i = 0
    first = walk(few, i, 0)
    base = set(int(c) for c in first.cycles)
    pairs = [(j, int(q)) for j in range(i, len(few.chains)) for q in few.starts[j]
             if len(base & set(few.where(j, int(q)).tolist())) <= 1]
    found, hist, fit, _ = clusters.clusters_with(few, i, 0)
    assert fit == len(pairs) > 0
    total = {(j, q): 6 + 2 + few.chains[j]["chain_value"] - 6 + 5 * (few.chains[j]["four_letter_joins"] > 0)
             for j, q in pairs}
    for t in set(total.values()):
        assert hist[2, t][0] == sum(v == t for v in total.values())
    mine = {tuple(m[1]) for t, _, m in found if len(m) == 2 and t % 5 == 0}
    good = set()
    for p in pairs:
        if total[p] % 5 == 0:
            try:
                if beside.problem([first, walk(few, *p)]) is not None:
                    good.add(p)
            except ValueError:
                pass
    assert good <= mine
    for p in mine - good:                                      # laid so that both leave the shared 1-cycle alike
        with pytest.raises(ValueError):
            beside.problem([first, walk(few, *p)])


def test_larger_sets_are_forests_of_chains(few):
    found, hist, _, _ = clusters.clusters_with(few, 0, 0)
    three = [m for _, _, m in found if len(m) == 3][:40]
    for t, _, m in found:
        four = any(few.chains[j]["four_letter_joins"] for j, _ in m)
        assert t == 6 + sum(few.chains[j]["chain_value"] - 6 for j, _ in m) + 5 * four
    for m in three:
        sets = [set(few.where(j, q).tolist()) for j, q in m]
        assert all(len(a & b) <= 1 for a, b in itertools.combinations(sets, 2))


def test_cut_open_gains_five_at_a_four_letter_join():
    T = clusters.Types(13)
    for d in T.chains:
        for start, mirrored in ((0, False), (77, True)):
            text, s = clusters.cut_open(d["chain"], start, mirrored)
            whole = lay(mirror(d["chain"]) if mirrored else d["chain"], 7, start)
            path = lay(text, 7, s)
            assert set(map(int, path.cycles)) == set(map(int, whole.cycles))
            assert path.score == d["chain_value"] + (5 if d["four_letter_joins"] else 0)
            assert path.closes or d["four_letter_joins"]


def test_the_mixed_finisher_takes_chains_beside_the_path():
    """a stored string with two floating 3-cycles: hand one over as a chain beside the main path and ask for the
    other one, with the loops of the stored string fixed"""
    pytest.importorskip("pysat")
    sys.path.insert(0, str(ROOT / "experiments" / "mixed_finish"))
    import json

    import mixed
    lines = [json.loads(x) for x in open(ROOT / "data" / "chain_parts" / "strings.jsonl")]
    d = next(x for x in lines if x["main_path"] == "666646646664466646646666")
    kM = lay(d["main_path"], 7, 0)
    ch, sets, masks = mixed.pool(7)
    walks = [lay("66666", 7, int(s)) for s in d["chain_starts"]]
    _, _, on, _, _ = mixed.usable(kM, 7, walks[:1])
    assert len(on) == 720 - 30 + 1 and not on[-1]
    other = frozenset(int(c) for c in walks[1].cycles)
    vid, _, _ = mixed.vertices(kM, walks[:1])
    hm, use, on, three, members = mixed.usable(kM, 7, walks[:1])
    M = mixed.Model(hm, on, members, 1)
    want = {int(q) for q in d["loops"]}
    hang = _hangs(kM, walks, want)
    options = [o + 1 for o in range(M.loops) if hang.get(int(use[M.who[o]])) is not None
               and int(vid[hang[int(use[M.who[o]])]]) == M.loop_hang[o]]
    assert len(options) == len(want)
    j = next(j for j, i in enumerate(three) if frozenset(np.flatnonzero(masks[i]).tolist()) == other)
    r = mixed.solve(kM, 1, 30, others=walks[:1], assume=options + [M.used[j]])
    assert r["result"] == "works" and set(r["loops"]) == want


def _hangs(kM, walks, loops):
    """{loop: the 1-cycle it hangs from} of a stored tree, found from the main path outwards"""
    from superperm.kernel import tables
    t = tables(7)
    reached, left, out = set(int(c) for c in kM.cycles), set(loops), {}
    chains = [set(int(c) for c in w.cycles) for w in walks]
    while left:
        for c in [c for c in chains if c & reached]:
            reached |= c
            chains.remove(c)
        for q in sorted(left):
            m = set(int(c) for c in t.tc_cycles[q])
            if m & reached:
                out[q] = next(iter(m & reached))
                reached |= m
                left.discard(q)
                break
        else:
            raise AssertionError("the stored loops are no tree")
    return out
