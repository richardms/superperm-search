from collections import Counter
from pathlib import Path

import numpy as np
import pytest

from superperm import all_perms, evaluate, overlap_graph, rank, route_to_string
from superperm.analysis import analyse, one_cycle_ids, report, two_cycle_of_jump

DATA = Path(__file__).resolve().parent.parent / "data"
EGAN = (DATA / "egan_7_5906.txt").read_text().strip()


def test_one_cycle_ids():
    ids = one_cycle_ids(7)
    W = overlap_graph(7)
    assert len(set(ids.tolist())) == 720 and (np.bincount(ids)[np.unique(ids)] == 7).all()
    a, b = np.nonzero(W == 1)
    assert (ids[a] == ids[b]).all()                    # weight-1 edges never leave a 1-cycle
    assert (all_perms(7)[np.unique(ids)][:, 0] == 0).all()


def test_two_cycles_have_the_right_shape():
    P, W, ids = all_perms(7), overlap_graph(7), one_cycle_ids(7)
    members = {}
    for a in range(5040):
        b = rank(np.r_[P[a, 2:], P[a, 1], P[a, 0]])
        assert W[a, b] == 2
        members.setdefault(two_cycle_of_jump(P[a]), set()).update([int(ids[a]), int(ids[b])])
    assert len(members) == 840                         # 7 * 5! 2-cycles
    assert all(len(m) == 6 for m in members.values())  # each a ring of six 1-cycles
    per_cycle = Counter(c for m in members.values() for c in m)
    assert set(per_cycle.values()) == {7}              # each 1-cycle lies in seven 2-cycles


def test_full_run_stays_in_its_two_cycle():
    P = all_perms(7)
    a = P[1234]
    landed = np.r_[a[2:], a[1], a[0]]
    end_of_full_run = np.r_[landed[6:], landed[:6]]     # six rotations later
    end_of_short_run = np.r_[landed[3:], landed[:3]]
    assert two_cycle_of_jump(end_of_full_run) == two_cycle_of_jump(a)
    assert two_cycle_of_jump(end_of_short_run) != two_cycle_of_jump(a)


def test_egan_decomposition():
    a = analyse(EGAN)
    assert a.length == 5906 and a.weight_counts == {1: 4196, 2: 826, 3: 17}
    assert (a.waste, a.unavoidable, a.reentries, a.heavy_jump_excess, a.excess) == (860, 719, 124, 17, 141)
    assert a.waste == evaluate(EGAN).wasted
    assert int(a.run_lengths.sum()) == 5040 and len(a.run_lengths) == 844
    assert a.run_length_counts() == {1: 2, 2: 60, 3: 66, 4: 62, 5: 52, 6: 2, 7: 600}
    patterns = Counter()
    for k, v in a.split_patterns().items():
        patterns[tuple(sorted(k))] += v
    assert patterns == {(7,): 600, (3, 4): 62, (2, 5): 52, (1, 6): 2, (2, 2, 3): 4}
    assert all(j.tail == (2, 1, 0) for j in a.jumps if j.weight == 3)
    stretches = a.two_cycle_stretches()
    assert sum(s[2] for s in stretches) == 826 and len({s[0] for s in stretches}) == 142
    assert a.two_cycle_usage() == {3: 4, 5: 14, 6: 124}
    assert sum(r + h for _, _, r, h in a.excess_by_position(20)) == 141
    sym = a.symmetry()
    assert sym is not None and sym["1"] == "1" and sym["2"] == "4"
    assert a.kernel_string().replace("|", "") == "".join(map(str, a.run_lengths.tolist()))
    assert "excess 141" in report(EGAN)


def test_identity_holds_for_every_known_string():
    files = ["egan_7_5906_all83.txt", "5907-jupiter.txt", "5908-egan.txt",
             "5912-derived-from-872.txt", "5913-palindromic.txt"]
    seen = Counter()
    for name in files:
        for s in (DATA / "known" / name).read_text().split():
            a = analyse(s)
            assert evaluate(s).valid and len(a.route) == 5040 and route_to_string(a.route) == s
            assert a.waste == a.unavoidable + a.reentries + a.heavy_jump_excess
            seen[a.length] += 1
            if a.length == 5906:
                assert a.excess == 141 and a.symmetry() is not None
                assert len({st[0] for st in a.two_cycle_stretches()}) == 142
    assert seen == {5906: 83, 5907: 1, 5908: 1, 5912: 1, 5913: 1}


@pytest.mark.parametrize("n,string", [(3, "123121321"), (4, "123412314231243121342132413214321")])
def test_small_cases(n, string):
    a = analyse(string, n)
    assert a.waste == a.unavoidable + a.reentries + a.heavy_jump_excess
    assert a.reentries == 0
