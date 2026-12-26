"""Whole-loop equivalence on the 91 published seven-symbol paths."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "every_path"))
sys.path.insert(0, str(ROOT / "experiments" / "never_hop"))

from loop_groups import groups  # noqa: E402
from superperm.routes import mirror  # noqa: E402


def known_paths():
    with open(ROOT / "data" / "never_hop" / "known_5905_paths.jsonl") as f:
        return [d["route"] for d in map(json.loads, f) if "route" in d]


def test_groups_preserve_paths_and_align_reversals():
    paths = known_paths()
    grouped = list(groups(paths))
    assert len(paths) == 91 and len(grouped) == 21
    assert grouped == list(groups(map(mirror, paths)))
    assert sorted(min(t, mirror(t)) for g in grouped for t in g) == sorted(min(t, mirror(t)) for t in paths)


def test_aligned_members_give_identical_solver_inputs():
    pytest.importorskip("numba")
    from whole import problem

    for group in groups(known_paths()):
        use, members, on = problem(group[0])
        for t in group[1:]:
            other_use, other_members, other_on = problem(t)
            assert np.array_equal(use, other_use)
            assert np.array_equal(members, other_members)
            assert np.array_equal(on, other_on)


def test_wider_verdicts_require_a_completed_unrestricted_source(monkeypatch):
    import wider_verdicts as w

    # One unmarked target per archive, including the reversed match in #132.
    pairs = [
        ("66664664666446664666446664663[213]646646666", "666646645[213]46646664466646664466646646666"),
        ("666646663[213]6[312]466646666[4321]666646664[312]5[213]466646666",
         "666646663[213]6[312]466646666[4321]666646664[312]6[132]366646666"),
        ("56664664666466646646663[213]65[213]4666466466466", "6646646646663[213]66[132]36664664666466646646665"),
        ("4[213]6366466466646646664664666466466646666", "4[213]6[312]366466466646646664664666466466646666"),
    ]
    targets = dict(pairs)
    subset = {}
    for name, (_, source) in zip(w.ARCHIVES, pairs):
        keep = {source}
        if name == w.WIDER:
            keep.update(targets)
        subset[name] = [d for d in w.records(name) if d["route"] in keep]
    monkeypatch.setattr(w, "records", subset.__getitem__)
    hits = list(w.matches())
    assert len(hits) == len(targets)
    assert {d["route"]: d["source"] for d in hits} == targets
    assert all(w.signature(d["aligned"]) == w.signature(d["source_aligned"]) for d in hits)

    for name, records in subset.items():
        for d in records:
            d["settle" if name == w.WIDER else "result"] = "open"
    assert not list(w.matches())
