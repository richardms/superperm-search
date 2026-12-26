"""Random repair (repair.py of experiments/rule_finish) on mirror pairs.

Result: on Egan's main path `666646664466646666` the best is 60 of 62 pairs after 200 million moves (temperature
0.15), the same shortfall as on the whole problem (121 of 124 loops).  A cover two pairs short is not near a finish.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "rule_finish"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from mirror import pair_problem, setup  # noqa: E402
from repair import _repair  # noqa: E402
from superperm.routes import build_string  # noqa: E402


def mirror_repair(text, moves=20_000_000, temp=0.2, seed=0, noise=0.1, tenure=10, n=7):
    """-> ("works", loops, moves) / ("open", (best, needed), moves) / (why not, None, 0)"""
    D, why = setup(text, n)
    if D is None:
        return why, None, 0
    hm, use, on = pair_problem(D)
    off = len(on) - int(on.sum())
    if off % (n - 2):
        return "dead", None, 0
    B = off // (n - 2)
    lists = [[] for _ in range(len(on))]
    for o, row in enumerate(hm):
        for c in row:
            lists[int(c)].append(o)
    vn = np.array([len(x) for x in lists], np.int32)
    if (vn[~on] == 0).any():
        return "dead", None, 0
    vh = np.full((len(on), max(1, int(vn.max()))), -1, np.int32)
    for c in range(len(on)):
        vh[c, :vn[c]] = lists[c]
    sol, sola = np.zeros(len(use), np.int32), np.zeros(len(use), np.int32)
    nF, best, used = _repair(hm, vh, vn, on, B, seed, moves, temp, noise, tenure, sol, sola)
    if nF < B:
        return "open", (int(best), B), int(used)
    loops = sorted({int(x) for o in sol[:B] for x in (use[o], D["sq"][use[o]])})
    assert build_string(text, loops, n, 0), text
    return "works", loops, int(used)
