"""Finish a main path with loops when some symbols are barred in added loops (no mirror pairs: any finish).

usage: whole.py ROUTE CAP [SYMBOLS e.g. 5 or 2,4 | -] [SEED]
       whole.py --all ROUTE CAP [SEED]      every single symbol in turn

"dead" is a proof for that set of loop bars only. The main path can still make those symbols hop.  With no symbol barred this is the plain search for any
finish (the same question as superperm.forest.settle, by another search order).
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mirror_finish"))
from mirror import search_pairs  # noqa: E402
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.kernel import tables  # noqa: E402
from superperm.routes import build_string, lay  # noqa: E402


def problem(text: str, barred=(), n: int = 7, start=0):
    """(loops that may be used, their 1-cycles, which 1-cycles are on the main path), or None if the path
    meets a 1-cycle twice."""
    t = tables(n)
    L = lay(text, n, start)
    if L is None:
        return None
    hop = np.array([int(x[0]) for x in t.tc_names])
    hop -= hop.min()
    on = np.zeros(t.n_cycles, bool)
    on[L.cycles] = True
    hits = on[t.tc_cycles].sum(axis=1)
    hits[sorted(L.forbidden)] = 99
    use = np.array([q for q in np.flatnonzero(hits <= 1) if hop[q] not in barred], np.int64)
    return use, np.array(t.tc_cycles)[use].astype(np.int32), on


def whole(text: str, barred=(), cap: float = 2e6, seed: int = 0, n: int = 7, start=0) -> dict:
    """barred: symbols counted from 0.  Returns result "works", "dead" or "open", and the string if it works."""
    P = problem(text, barred, n, start)
    out = dict(route=text, still=[b + 1 for b in barred], cap=int(cap), seed=seed)
    if P is None:
        return dict(out, result="meets a 1-cycle twice", nodes=0, seconds=0.0)
    use, hm, on = P
    t0 = time.time()
    res, chosen, nodes = search_pairs(hm, on, int(cap), seed)
    out.update(result=res, nodes=int(nodes), seconds=round(time.time() - t0, 1))
    if res == "works":
        loops = sorted(int(use[o]) for o in chosen)
        w = build_string(text, loops, n, start)
        assert w and is_superpermutation(w, n)
        out.update(length=len(w), string=w, loops=loops)
    return out


if __name__ == "__main__":
    if sys.argv[1] == "--all":
        text, cap = sys.argv[2], float(sys.argv[3])
        seed = int(sys.argv[4]) if len(sys.argv) > 4 else 0
        for z in range(7):
            r = whole(text, [z], cap, seed)
            print({k: v for k, v in r.items() if k not in ("string", "loops", "route")}, flush=True)
    else:
        text, cap = sys.argv[1], float(sys.argv[2])
        barred = [int(c) - 1 for c in sys.argv[3].split(",")] if len(sys.argv) > 3 and sys.argv[3] != "-" else []
        seed = int(sys.argv[4]) if len(sys.argv) > 4 else 0
        r = whole(text, barred, cap, seed)
        print({k: v for k, v in r.items() if k not in ("string", "loops")}, flush=True)
