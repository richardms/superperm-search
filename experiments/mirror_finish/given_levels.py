"""Where does the difficulty of finishing a short main path sit?  A measurement on finishes that are known.

For a known mirror-symmetric finish, give the search every loop down to some depth of the tree (depth 1 = the
loops that hang on the main path itself) and let it find the rest in mirror pairs.  The fewer loops are given,
the more steps it needs: with 20 of 122 loops given about 1,000 to 3,000 steps, with 12 of 124 about 50,000 to
130,000, with 10 of 124 about 2 million, with 4 of 118 more than 3 million.  With none given it does not finish
in 100 million.  docs/mirror_finish.md has the table.

usage: given_levels.py STRINGS.txt INDEX [CAP]
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm.corpus import decode  # noqa: E402
from mirror import search_pairs, setup  # noqa: E402


def depths(D, loops) -> dict:
    """loop -> depth in the tree (1 = hangs on the main path)"""
    t, L = D["t"], D["L"]
    reached = {int(c): 0 for c in L.cycles}
    todo, dep = set(loops), {}
    while todo:
        new = []
        for q in todo:
            members = [int(c) for c in t.tc_cycles[q]]
            h = [c for c in members if c in reached]
            if len(h) == 1:
                new.append((q, reached[h[0]] + 1, members, h[0]))
        assert new, "the loops do not form a tree on this main path"
        for q, d, members, h in new:
            dep[q] = d
            todo.discard(q)
        for q, d, members, h in new:
            for c in members:
                if c != h:
                    reached[c] = d
    return dep


def rest_problem(D, given):
    """the problem of pairs with the 1-cycles of the given loops counted as reached"""
    t, L, sq, pair, n = D["t"], D["L"], D["sq"], D["pair"], D["n"]
    on = np.zeros(t.n_cycles, bool)
    on[L.cycles] = True
    for q in given:
        on[t.tc_cycles[q]] = True
    hits = on[t.tc_cycles].sum(axis=1)
    hits[sorted(L.forbidden)] = 99
    hits[list(given)] = 99
    hm = []
    for q in np.flatnonzero(hits <= 1):
        q = int(q)
        if int(sq[q]) <= q:
            continue
        members = [int(pair[c]) for c in t.tc_cycles[q]]
        if len(set(members)) == n - 1:
            hm.append(members)
    on_p = np.zeros(D["pairs"], bool)
    on_p[pair[np.flatnonzero(on)]] = True
    return np.array(hm, np.int32).reshape(-1, n - 1), on_p


if __name__ == "__main__":
    strings = [line.strip() for line in open(sys.argv[1]) if line.strip()]
    which = int(sys.argv[2])
    cap = int(float(sys.argv[3])) if len(sys.argv) > 3 else 3_000_000
    text, loops = decode(strings[which], 7)
    D, why = setup(text)
    assert D is not None, why
    dep = depths(D, loops)
    deepest = max(dep.values())
    print(text, "| loops", len(dep), "| loops by depth", [sum(1 for v in dep.values() if v == k) for k in range(1, deepest + 1)], flush=True)
    for d in range(deepest - 1, -1, -1):
        given = [q for q, v in dep.items() if v <= d]
        hm, on_p = rest_problem(D, given)
        runs = [search_pairs(hm, on_p, cap, seed) for seed in range(3)]
        print("given down to depth", d, "| loops given", len(given), "| pairs still to find", (len(dep) - len(given)) // 2,
              "|", [(r[0], r[2]) for r in runs], flush=True)
