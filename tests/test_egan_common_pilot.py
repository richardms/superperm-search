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
