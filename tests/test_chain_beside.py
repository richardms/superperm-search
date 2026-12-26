"""Main paths beside a fixed set of closed chains (issue 112, docs/chain_parts.md section 3.6)."""
import collections
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "experiments" / "chain_parts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import beside                                                 # noqa: E402
import parts                                                  # noqa: E402
import paths_of_value                                         # noqa: E402
from superperm.routes import lay, mirror                      # noqa: E402


@pytest.fixture(scope="module")
def CH():
    return parts.Chains(beside.CHAIN)


def test_bound_table_is_the_one_of_the_record_make():
    wide = beside.gtable(24, *beside.MAKES["wide"]).tolist()
    assert wide == beside.gtable(24, *beside.MAKES["record"]).tolist()
    assert wide == [0, 1, 2, 3, 4, 5, 5, 5, 6, 7, 7, 7, 8, 9, 9, 9, 10, 10, 10, 11, 12, 12, 12, 13, 14]


def test_lister_against_the_lists_of_every_main_path(CH):
    # The chain laid first and the main paths found in what it leaves, against every main path of the value with
    # the chain placed after.  A main path with a chain is found once for each of the 8 symmetries of the chain.
    # A palindrome with a placement and with the mirror image of that placement are the same thing, so its
    # placements count 4.
    old = collections.Counter()
    for text in paths_of_value.paths(13, 25):
        kM = lay(text, 7, 0)
        w = 4 if mirror(text) == text else 8
        old["float"] += w * len(parts.floating(kM, CH))
        old["touch"] += w * len(parts.touching(kM, CH))
    found, nout, nodes = beside.free_paths([CH.items[0]], 13, 25, *beside.MAKES["record"], touch=True)
    new = collections.Counter("touch" if CH.mask[0][lay(text, 7, s).cycles].any() else "float" for text, s in found)
    assert len(parts.stabiliser(CH.mask[0], 7)) == 8
    assert dict(old) == dict(new) == {"float": 2824, "touch": 336}


def test_six_chains(CH):
    sets = beside.chain_sets(CH, 6)
    assert sorted(size for members, size in sets) == [210, 1680]              # 1,890 sets of six
    counts = []
    for members, size in sorted(sets, key=lambda x: -x[1]):
        items = [CH.items[i] for i in members]
        used = CH.mask[list(members)].any(axis=0)
        assert int(used.sum()) == 528                                         # 192 of the 720 1-cycles are left
        three, n3, _ = beside.free_paths(items, 3, 30, *beside.MAKES["wide"], touch=True)
        four, n4, _ = beside.free_paths(items, 4, 30, *beside.MAKES["wide"], touch=True)
        counts.append((n3, n4))
        assert all(text == "666" for text, s in three)
        assert all(beside.verdict(text, s, items)["result"] == "fails the first test" for text, s in three)
    assert counts == [(12, 0), (0, 0)]


def test_problem_is_tree_problem_for_one_chain(CH):
    C3 = parts.Chains("66666")
    n = 0
    for text in ("66664666466466646666", "6664664666"):
        kM = lay(text, 7, 0)
        for C in (CH, C3):
            for mode, idx in (("touch", parts.touching(kM, C)), ("float", parts.floating(kM, C))):
                for i in idx[:12]:
                    it = C.items[i]
                    a = parts.tree_problem(kM, [it] if mode == "touch" else [], [it] if mode == "float" else [])
                    b = beside.problem([kM, it[2]])
                    assert (a is None) == (b is None)
                    if a is not None:
                        assert all(np.array_equal(x, y) for x, y in zip(a, b))
                    n += 1
    assert n > 40
    two = [CH.items[0][2], CH.items[int(np.flatnonzero(CH.mask[:, CH.mask[0]].sum(axis=1) == 2)[0])][2]]
    with pytest.raises(ValueError):
        beside.problem(two)                                                   # two shared 1-cycles


def test_five_chains_and_a_3_cycle_without_a_main_path(tmp_path):
    tot = beside.chains_only(5, 1, str(tmp_path / "out.jsonl"), sat=30.0)
    assert tot == {"sets": 42, "fails the first test": 34, "dead": 8}
