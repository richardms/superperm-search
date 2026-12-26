"""Finish a mirror-symmetric main path: loops in mirror pairs with optional symbol bars.

The mirror pairs alone leave the search too hard on short main paths (not one of Egan's 5,906 main paths is
finished in 100 million steps).  Barring one symbol in the added loops, a symbol that the mirror renaming
keeps in place, makes it workable: four of Egan's seven main paths finish in 4 to 39 million steps.
Every loop is a 2-cycle "one symbol hops through the cyclic order of the other six"; barring symbol z leaves
out the 120 loops in which z hops. The main path may still make z hop.

"dead" is a proof for this family only (mirror pairs with the requested loop bars).  `plain=True` drops the bar and
searches all mirror-symmetric finishes.

Barring two symbols (two that the renaming keeps in place, or two that it swaps) is a tighter family still;
it is the one that finishes short main paths of value 5 (strings of 5,907) in seconds.

usage: finish.py ROUTE CAP [SEED] [SYMBOLS e.g. 5 or 1,5 | plain | two]
       no fourth argument: every single symbol the renaming keeps in place;  two: every pair as above
"""
from __future__ import annotations

import itertools
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.routes import build_string  # noqa: E402
from mirror import kept_symbols, pair_problem, search_pairs, setup  # noqa: E402


def renamed(s: str) -> str:
    names: dict[str, str] = {}
    return "".join(names.setdefault(ch, str(len(names) + 1)) for ch in s)


def solve(D, barred=(), cap: int = 50_000_000, seed: int = 0, P=None):
    """-> ("works", loops, nodes) / ("dead", None, nodes) / ("open", None, nodes).  barred: symbols (0 to n-1)."""
    t = D["t"]
    hm, use, on_p = P if P is not None else pair_problem(D)
    lo = int(min(int(x[0]) for x in t.tc_names))
    hop = np.array([int(t.tc_names[q][0]) - lo for q in use])
    # Each row represents both loops. An explicit bar can name just the second hop.
    barred = set(barred)
    if any(z < 0 or z >= D["n"] for z in barred):
        raise ValueError("barred symbol outside the alphabet")
    partners = {int(D["relabel"][z]) - 1 for z in barred}
    keep = ~np.isin(hop, list(barred | partners))
    res, chosen, nodes = search_pairs(hm[keep], on_p, cap, seed)
    if res != "works":
        return res, None, nodes
    loops = set()
    for o in chosen:
        q = int(use[keep][o])
        loops.add(q)
        loops.add(int(D["sq"][q]))
    return "works", sorted(loops), nodes


def cases(D, bars: int = 1):
    """The sets of symbols to bar: singles the renaming keeps in place, or pairs (two kept, or two swapped)."""
    kept = kept_symbols(D)
    if bars == 0:
        return [()]
    if bars == 1:
        return [(z,) for z in kept]
    rel = D["relabel"]
    swapped = sorted({tuple(sorted((i, int(rel[i]) - 1))) for i in range(len(rel)) if rel[i] != str(i + 1)})
    return list(itertools.combinations(kept, 2)) + swapped


def finish(text: str, cap: int = 50_000_000, seed: int = 0, symbols=None, n: int = 7, bars: int = 1):
    """One record per set of barred symbols tried.  symbols: explicit list of tuples (0 to n-1), else `cases(D, bars)`."""
    D, why = setup(text, n)
    if D is None:
        return [dict(route=text, result=why)]
    P = pair_problem(D)
    out = []
    for zs in (cases(D, bars) if symbols is None else symbols):
        t0 = time.time()
        res, loops, nodes = solve(D, list(zs), cap, seed, P)
        rec = dict(route=text, still=[z + 1 for z in zs], result=res, nodes=nodes, seconds=round(time.time() - t0, 1))
        if res == "works":
            w = build_string(text, loops, n, 0)
            assert w is not None and is_superpermutation(w, n), text
            rec.update(length=len(w), mirror=renamed(w) == renamed(w[::-1]), loops=loops, string=w)
        out.append(rec)
    return out


if __name__ == "__main__":
    text, cap = sys.argv[1], int(float(sys.argv[2]))
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    arg = sys.argv[4] if len(sys.argv) > 4 else None
    if arg == "plain":
        recs = finish(text, cap, seed, bars=0)
    elif arg == "two":
        recs = finish(text, cap, seed, bars=2)
    elif arg:
        recs = finish(text, cap, seed, [tuple(int(c) - 1 for c in arg.split(","))])
    else:
        recs = finish(text, cap, seed)
    for rec in recs:
        print({k: v for k, v in rec.items() if k not in ("loops", "string")}, flush=True)
        if rec.get("string"):
            print(rec["string"])
