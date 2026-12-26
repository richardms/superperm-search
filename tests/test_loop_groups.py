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
