"""Common-fragment screens for Egan's 5,906 family (#202).

Run from the root: python -m experiments.path_relink.egan_common_pilot --seconds 10
The pair selection uses fixed canonical orientations, not a best-alignment search.
"""
from __future__ import annotations

import argparse
import itertools
import json
from collections import Counter
from pathlib import Path
from time import monotonic

import numpy as np
from scipy.optimize import linear_sum_assignment

from superperm.common_fragments import common_fragments, first_route, render, search, weight
from superperm.corpus import canonical
from superperm.resolve_bounds import assignment_arc_bounds
from experiments.path_relink.common_pilot import fingerprint, published

ROOT = Path(__file__).resolve().parents[2]


def pair_screen(a, b, target):
    """Unrestricted join assignment bound plus surviving weight>=5 arcs.

    The diagonal is forbidden and dummy start/end arcs cost zero.
    The returned lower bound is in letters, not join cost.
    """
    f = common_fragments(a, b)
    n = len(a[0])
    m = len(f)
    fixed = n + sum(weight(p, q) for z in f for p, q in zip(z, z[1:]))
    cost = np.array([[weight(x[-1], y[0]) for y in f] for x in f], dtype=np.int64)
    lower, forced = assignment_arc_bounds(cost)
    # Independently cross-check the assignment optimum with SciPy's solver.
    c = np.zeros((m+1, m+1), dtype=np.int64)
    c[:m, :m] = cost
    np.fill_diagonal(c, (m+1) * n + 1)
    x, y = linear_sum_assignment(c)
    if int(c[x, y].sum()) != lower:
        raise RuntimeError("assignment implementations disagree")
    allowed = (forced[:m, :m] <= target-fixed) & ~np.eye(m, dtype=bool)
    return dict(common_nodes=m, lower_length=fixed+lower,
                heavy_arcs=int(np.count_nonzero(allowed & (cost >= 5))))


def selected_pairs(routes, max_broken=96):
    edges = [set(zip(r, r[1:])) for r in routes]
    return sorted((len(edges[i]-edges[j]), i, j)
                  for i, j in itertools.combinations(range(len(routes)), 2)
                  if len(edges[i]-edges[j]) <= max_broken)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, default=10)
    args = parser.parse_args()
    if args.seconds <= 0:
        parser.error("positive time budget required")
    archive = set(published())
    words = sorted({canonical(w) for w in
                    (ROOT / "data/known/egan_7_5906_all83.txt").read_text().split()},
                   key=fingerprint)
    if len(words) != 83 or any(len(w) != 5906 for w in words):
        raise RuntimeError("unexpected Egan corpus")
    routes = [first_route(w, 7) for w in words]
    if any(render(r) != w for r, w in zip(routes, words)):
        raise RuntimeError("parent route does not spell its word")
    counts = Counter()
    for d, i, j in selected_pairs(routes):
        a, b = routes[i], routes[j]
        row = dict(a=fingerprint(words[i]), b=fingerprint(words[j]), broken=d,
                   target=5905, **pair_screen(a, b, 5905))
        if row["common_nodes"] != d+1:
            raise RuntimeError("bad fragment count")
        if row["lower_length"] > 5905:
            row["full_status"] = "assignment_none"
        elif d < 96 or counts[d] == 0:
            # All seven closest pairs and one deterministic next-band pair.
            # Run both joins domains separately; a cap-4 negative with
            # surviving heavy arcs is not an unrestricted negative.
            for cap in (4, 7):
                t = monotonic()
                result = search(a, b, archive, 5905, cap, args.seconds)
                tag = "cap4" if cap == 4 else "full"
                row[tag + "_status"] = result.status
                row[tag + "_seconds"] = round(monotonic()-t, 3)
                row[tag + "_archived"] = result.archived_tours
                if result.word is not None:
                    row[tag + "_word"] = result.word
        else:
            row["full_status"] = "not_run"
        counts[d] += 1
        print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
