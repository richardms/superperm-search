from pathlib import Path

import numpy as np
import pytest

from superperm import evaluate, route_to_string, string_to_route
from superperm.kernel import build_route, components, make_kernel, tables
from superperm.kernel_search import search
from superperm.structure import structure

DATA = Path(__file__).resolve().parent.parent / "data"
TEODORESCU = "4666446666-6666466636666-666646646666-666646646666-6666366646666-6666446664"


def test_tables():
    t = tables(7)
    assert t.n_two_cycles == 840 and t.tc_exits.shape == (840, 6)
    assert len({tuple(sorted(r)) for r in t.tc_cycles.tolist()}) == 840
    assert (np.bincount(t.tc_cycles.ravel()) == 7).all()          # each 1-cycle lies in seven 2-cycles
    assert (t.w1_inv[t.w1] == np.arange(5040)).all()


def test_kernel_scores():
    assert make_kernel("666646664466646666").score == 10
    k = make_kernel(TEODORESCU)
    assert (k.score, len(k.cycles), len(k.w3_exits), len(k.w4_exits)) == (15, 390, 64, 5)
    assert make_kernel("5555", n=6).score == 4 and make_kernel("444", n=5).score == 3
    assert make_kernel("6666666") is None                            # runs into itself


def test_all_known_5906_strings_rebuild_from_their_structure():
    t = tables(7)
    number = {name: i for i, name in enumerate(t.tc_names)}
    for s in (DATA / "known" / "egan_7_5906_all83.txt").read_text().split():
        st, route = structure(s), string_to_route(s)
        kernel = make_kernel(st.kernel_digits, int(route[0]))
        chosen = [number[name] for name in st.tree_two_cycles]
        assert components(kernel, chosen) == 1
        assert route_to_string(build_route(kernel, chosen)) == s


def test_rebuilt_5905_string():
    s = (DATA / "n7_5905_rebuilt_from_teodorescu_kernel.txt").read_text().strip()
    assert evaluate(s).valid and len(s) == 5905
    st = structure(s)
    assert st.score == 15 and st.excess == st.predicted_excess == 140 and st.is_tree
    assert len(st.tree_two_cycles) == 66 and st.heavy_jumps == {3: 64, 4: 5}


def test_kernel_search_finds_egans_kernels():
    found = {digits for score, digits in search(7, 10, 18)}
    assert {"666646664466646666", "666466646646664666"} <= found
    assert all(make_kernel(d).score == 10 for d in found)
    assert not list(search(7, 10, 14))


def test_completion_solver():
    pytest.importorskip("ortools")
    from superperm.complete_tree import complete_tree
    for n, digits, length in [(5, "444", 153), (6, "5555", 872), (7, TEODORESCU, 5905)]:
        status, route, chosen, _ = complete_tree(make_kernel(digits, n=n), seconds=120)
        assert status == "solved"
        s = route_to_string(route, n)
        assert evaluate(s, n).valid and len(s) == length
    # a kernel whose leftover 1-cycles cannot be split into groups of n-2 has no completion
    assert complete_tree(make_kernel("5", n=6))[0] == "infeasible"


def test_completion_depth_limit():
    pytest.importorskip("ortools")
    from superperm.complete_tree import complete_tree

    kernel = make_kernel("444", n=5)
    assert complete_tree(kernel, max_depth=1, workers=1)[0] == "infeasible"
    status, route, chosen, _ = complete_tree(kernel, max_depth=None, workers=1)
    assert status == "solved" and len(chosen) == 4
    s = route_to_string(route, 5)
    assert evaluate(s, 5).valid and len(s) == 153
