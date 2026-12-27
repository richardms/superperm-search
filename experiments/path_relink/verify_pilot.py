"""Independent optional HiGHS check of the completed common-fragment pilot.

    python -m experiments.path_relink.verify_pilot

Requires SciPy. Uses positional (MTZ) subtour constraints, not CP-SAT
circuits. Blocks just the two archived parent tours in each completed
row; infeasibility then also certifies that no third tour fits the cap.
"""
import argparse
import json

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import lil_matrix

from .common_pilot import ROOT, fingerprint, published


def route(s):
    return list(dict.fromkeys(s[i:i+7] for i in range(len(s)-6)
                              if len(set(s[i:i+7])) == 7))


def gap(a, b):
    return 7 - max(k for k in range(7) if a.endswith(b[:k]))


def verify(a, b, seconds):
    shared = set(zip(a, a[1:])) & set(zip(b, b[1:]))
    nodes, start = [], 0
    for i, step in enumerate(zip(a, a[1:]), 1):
        if step not in shared:
            nodes.append(a[start:i])
            start = i
    nodes.append(a[start:])
    m = len(nodes)
    budget = 5905 - 7 - sum(gap(p, q) for f in nodes for p, q in zip(f, f[1:]))
    cost = {(i, j): gap(f[-1], g[0]) for i, f in enumerate(nodes)
            for j, g in enumerate(nodes) if i != j and gap(f[-1], g[0]) <= 4}
    cost.update({(m, i): 0 for i in range(m)})
    cost.update({(i, m): 0 for i in range(m)})
    arcs, rows, lo, hi = list(cost), [], [], []
    idx = {e: i for i, e in enumerate(arcs)}
    k = len(arcs)

    def add(r, l, h):
        rows.append(r)
        lo.append(l)
        hi.append(h)

    for i in range(m+1):
        add({idx[e]: 1 for e in arcs if e[0] == i}, 1, 1)
        add({idx[e]: 1 for e in arcs if e[1] == i}, 1, 1)
    add({idx[e]: w for e, w in cost.items()}, -np.inf, budget)
    # Position u_j >= u_i + 1 whenever real edge i->j is used.
    # Summing on any real subtour gives an impossible strict increase.
    for (i, j), v in idx.items():
        if i != m and j != m:
            add({k+i: 1, k+j: -1, v: m}, -np.inf, m-1)
    for r in (a, b):
        position = {p: i for i, p in enumerate(r)}
        order = sorted(range(m), key=lambda i: position[nodes[i][0]])
        expanded = [p for i in order for p in nodes[i]]
        assert expanded == r
        tour = [m] + order + [m]
        add({idx[e]: 1 for e in zip(tour, tour[1:])}, -np.inf, m)
    mat = lil_matrix((len(rows), k+m))
    for i, r in enumerate(rows):
        for j, v in r.items():
            mat[i, j] = v
    return milp(np.zeros(k+m), integrality=np.r_[np.ones(k), np.zeros(m)],
                bounds=Bounds(np.r_[np.zeros(k), np.ones(m)], np.r_[np.ones(k), m*np.ones(m)]),
                constraints=LinearConstraint(mat.tocsr(), lo, hi),
                options={"time_limit": seconds})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, default=30)
    args = parser.parse_args()
    words = {fingerprint(w): w for w in published()}
    for row in map(json.loads, (ROOT / "data/path_relink/common_pilot.jsonl").open()):
        if row["status"] != "none":
            continue
        res = verify(route(words[row["a"]]), route(words[row["b"]]), args.seconds)
        print(row["a"], row["b"], res.status, res.message, flush=True)
        if res.status != 2:
            raise RuntimeError("independent infeasibility not established")


if __name__ == "__main__":
    main()
