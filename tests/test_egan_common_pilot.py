import itertools

import pytest

pytest.importorskip("ortools")
pytest.importorskip("scipy")

from experiments.path_relink.egan_common_pilot import pair_screen, selected_pairs
from superperm.common_fragments import common_fragments, first_route, render


def test_assignment_is_a_lower_bound_for_every_path():
    a = tuple(itertools.permutations("123"))
    a = tuple(map("".join, a))
    for b in (a, a[::-1], a[2:]+a[:2]):
        f = common_fragments(a, b)
        exact = min(len(render(tuple(p for i in o for p in f[i])))
                    for o in itertools.permutations(range(len(f))))
        for target in (exact-1, exact):
            row = pair_screen(a, b, target)
            assert row["common_nodes"] == len(f)
            assert row["lower_length"] <= exact
            assert row["heavy_arcs"] == 0


def test_pair_selection_uses_broken_directed_edges():
    a = first_route("123121321", 3)
    routes = [a, a[1:]+a[:1], a[::-1]]
    assert selected_pairs(routes, 1) == [(1, 0, 1)]
    assert selected_pairs(routes, 5) == [(1, 0, 1), (5, 0, 2), (5, 1, 2)]


def test_recorded_pilot_statuses():
    import json
    from collections import Counter
    from experiments.path_relink.egan_common_pilot import ROOT

    rows = [json.loads(line) for line in
            (ROOT / "data/path_relink/egan_common_pilot.jsonl").read_text().splitlines()]
    assert len(rows) == len({(r["a"], r["b"]) for r in rows}) == 63
    assert Counter(r["broken"] for r in rows) == {24: 4, 48: 2, 72: 1, 96: 56}
    assert all(r["common_nodes"] == r["broken"]+1 for r in rows)
    assert all(r["lower_length"] <= r["target"] and r["heavy_arcs"] > 0 for r in rows)
    assert Counter(r.get("cap4_status", "not_run") for r in rows) == {
        "none": 7, "time": 1, "not_run": 55}
    assert Counter(r["full_status"] for r in rows) == {
        "none": 6, "time": 2, "not_run": 55}
    assert all(not r.get("cap4_word") and not r.get("full_word") for r in rows)


def _brute_minimum(a, b, cap):
    # Independently enumerate *all* Hamiltonian permutation orders, not
    # the verifier's decomposition or any assignment-based pruning.
    shared = set(zip(a, a[1:])) & set(zip(b, b[1:]))
    n = len(a[0])
    best = None
    for tour in itertools.permutations(a):
        edges = set(zip(tour, tour[1:]))
        if not shared <= edges:
            continue
        length = n
        for p, q in zip(tour, tour[1:]):
            w = next(k for k in range(1, n+1) if p[k:] == q[:n-k])
            if (p, q) not in shared and w > cap:
                break
            length += w
        else:
            best = length if best is None else min(best, length)
    return best


def test_pysat_verifier_matches_every_small_order_at_tight_bounds():
    pytest.importorskip("pysat")
    from experiments.path_relink.verify_egan_common_pilot import verify

    a = tuple(first_route("123121321", 3))
    # Identical routes (one node), no common edges, a rotation and
    # several partial chains with different internal/boundary costs.
    alternatives = (a, a[::-1], a[2:]+a[:2],
                    (a[0], a[2], a[1], a[3], a[5], a[4]),
                    tuple(sorted(a)))
    positives = negatives = 0
    for b in alternatives:
        for cap in (1, 2, 3, 4):
            optimum = _brute_minimum(a, b, cap)
            if optimum is None:
                assert verify(a, b, cap, 5, target=18) == "none"
                negatives += 1
                continue
            for target, expected in ((optimum-1, "none"), (optimum, "sat"),
                                     (optimum+1, "sat")):
                assert verify(a, b, cap, 5, target=target) == expected
                positives += expected == "sat"
                negatives += expected == "none"
    assert (positives, negatives) == (34, 20)


def test_pysat_verifier_rejects_disconnected_cycle_cover():
    pytest.importorskip("pysat")
    from experiments.path_relink.verify_egan_common_pilot import verify, route

    a = tuple(map("".join, itertools.permutations("123")))
    b = a[::-1]  # no common edges; every permutation is a singleton
    assert not (set(zip(a, a[1:])) & set(zip(b, b[1:])))

    # At cap 1, the two rotation orbits are disconnected. A dummy
    # inserted into the first gives a feasible degree-only cycle
    # cover: five real edges of weight 1 and two zero dummy arcs.
    cover = (("dummy", "123", "231", "312"),
             ("132", "321", "213"))
    edges = [(p, q) for c in cover for p, q in zip(c, c[1:]+c[:1])]
    assert {p for p, _ in edges} == {q for _, q in edges} == set(a) | {"dummy"}
    assert sum(p != "dummy" and q != "dummy" for p, q in edges) == 5
    assert all(p == "dummy" or q == "dummy" or p[1:] == q[:-1] for p, q in edges)
    assert _brute_minimum(a, b, 1) is None
    assert verify(a, b, 1, 5, target=8) == "none"  # must cut a subtour
    # Allow a 2-letter join: the known nine-letter string is feasible.
    assert len(route("123121321", 3)) == 6
    assert _brute_minimum(a, b, 2) == 9
    assert verify(a, b, 2, 5, target=8) == "none"
    assert verify(a, b, 2, 5, target=9) == "sat"
