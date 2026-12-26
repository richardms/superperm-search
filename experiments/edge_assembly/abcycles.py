"""AB-cycles between known strings of seven symbols (issue 178): for random pairs of tours, how many cities have
different successors, how many AB-cycles these form and what share of them the largest one holds.

    python experiments/edge_assembly/abcycles.py OUT.json [PAIRS 200]

Tours are read from data/known/5905/*.txt (the strings of 5,905) and data/known/egan_7_5906_all83.txt; a string
becomes the tour of its permutations in the order of their first windows, closed through a dummy city."""
from __future__ import annotations

import itertools
import json
import random
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
N = 7
INDEX = {"".join(p): i for i, p in enumerate(sorted(itertools.permutations("1234567")))}
DUMMY = len(INDEX)


def tour(s: str) -> list[int]:
    seen, order = set(), []
    for i in range(len(s) - N + 1):
        k = INDEX.get(s[i:i + N])
        if k is not None and k not in seen:
            seen.add(k)
            order.append(k)
    assert len(order) == DUMMY
    nx = [0] * (DUMMY + 1)
    for a, b in zip(order, order[1:]):
        nx[a] = b
    nx[order[-1]], nx[DUMMY] = DUMMY, order[0]
    return nx


def ab_cycles(A: list[int], B: list[int]) -> tuple[int, list[int]]:
    """-> (cities whose successors differ, sizes of the AB-cycles, largest first).  For directed tours the
    AB-cycles are the cycles of v -> (predecessor in B of the successor in A of v) on those cities."""
    pv = [0] * len(B)
    for v, w in enumerate(B):
        pv[w] = v
    diff = [v for v in range(len(A)) if A[v] != B[v]]
    seen, sizes = set(), []
    for v in diff:
        if v in seen:
            continue
        u, k = v, 0
        while True:
            seen.add(u)
            k += 1
            u = pv[A[u]]
            if u == v:
                break
        sizes.append(k)
    return len(diff), sorted(sizes, reverse=True)


def known() -> tuple[list[str], list[str]]:
    rec = ["".join(p.read_text().split()) for p in sorted((ROOT / "data" / "known" / "5905").glob("*.txt"))]
    egan = [x.strip() for x in open(ROOT / "data" / "known" / "egan_7_5906_all83.txt") if x.strip()]
    return rec, egan


def summary(pairs: int = 200) -> dict:
    """The numbers of data/edge_assembly/abcycles.json: random pairs (seed 178) within and between the families;
    pairs of one string with itself are left out."""
    rec, egan = known()
    R, E = [tour(s) for s in rec], [tour(s) for s in egan]
    rng = random.Random(178)
    out = {}
    for name, P, Q in (("5905 x 5905", R, R), ("5905 x Egan 5906", R, E), ("Egan 5906 x Egan 5906", E, E)):
        rows = []
        for _ in range(pairs):
            A, B = rng.choice(P), rng.choice(Q)
            d, sz = ab_cycles(A, B)
            if d:
                rows.append((d, len(sz), sz[0] / d))
        out[name] = dict(pairs=len(rows), differing_median=st.median(r[0] for r in rows),
                         cycles_median=st.median(r[1] for r in rows), cycles_least=min(r[1] for r in rows),
                         cycles_most=max(r[1] for r in rows),
                         largest_share_median=round(st.median(r[2] for r in rows), 3))
    return out


if __name__ == "__main__":
    res = summary(int(sys.argv[2]) if len(sys.argv) > 2 else 200)
    for name, v in res.items():
        print(name, v)
    json.dump(res, open(sys.argv[1], "w"), indent=1)
