"""Verify the #155 disconnected cuts without a SAT solver or #186's branch."""

import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments/wall"))
from root_reachability import rootless_cycles
from superperm.kernel import components, tables
from superperm.routes import lay

DATA = json.loads((ROOT / "data/wider_wall/rootless_pending_155.json").read_text())


@pytest.mark.parametrize("case", DATA["certificates"], ids=lambda d: d["key"][:12])
def test_disconnected_cut(case):
    t = tables(7)
    assert case["source_verdict"] == "pending"
    assert case["main_paths"] == [case["route"]]
    route = case["route"]
    path = lay(route, 7, 0)
    assert path is not None and path.score == 15 and len(path.rows) == case["rows"] == 34
    on = set(path.cycles)
    cut = set(case["rootless_cycles"])
    assert len(cut) == 30 and not (cut & on)
    assert cut <= set(range(t.n_cycles))
    # Direct check of the cut, independent of the reachability routine:
    # every possible whole loop is either wholly inside or disjoint from U.
    usable = []
    forbidden = path.forbidden
    off_groups = [{c} for c in range(t.n_cycles) if c not in on]
    for i, members in enumerate(t.tc_cycles):
        vertices = set(map(int, members))
        if i in forbidden or len(vertices & on) > 1:
            continue
        usable.append(i)
        assert not (vertices & cut) or vertices <= cut
        # Off-path co-cover component sizes, without the new BFS.
        off = vertices - on
        hit = [s for s in off_groups if s & off]
        off_groups = [s for s in off_groups if not s & off] + [set().union(*hit)]
    assert sorted(map(len, off_groups)) == [30, 505]
    assert components(path, usable) == 2

    # Check the published same-direction group key from these exact loop IDs.
    mask = np.zeros(t.n_cycles, dtype=bool)
    mask[path.cycles] = True
    key = hashlib.sha256(mask.tobytes() + b"|" + np.asarray(usable, dtype=np.int64).tobytes()).hexdigest()
    assert key == case["key"]
    assert rootless_cycles(route) == sorted(cut)


def test_known_5905_positive_controls():
    rows = [json.loads(s) for s in (ROOT / "data/never_hop/known_5905_paths.jsonl").read_text().splitlines()]
    routes = [d["route"] for d in rows if "route" in d]
    assert len(routes) == 91
    assert all(rootless_cycles(r) == [] for r in routes)


def test_certificate_inventory():
    cases = DATA["certificates"]
    assert DATA["source_unresolved_groups"] == 2058
    assert len(cases) == len({d["key"] for d in cases}) == 3
    assert len({r for d in cases for r in d["main_paths"]}) == 3
