"""Read a string back as main line and excursions, without any of the tools that built it (issue 112).

An excursion leaves a permutation p by a step that is not the plain rotation of p and comes back at the rotation of
p.  What is in no excursion is the main line.  A loop is an excursion whose own permutations (those in no deeper
excursion) fill five 1-cycles; a hung whole 3-cycle is one whose own permutations fill 29.

    python experiments/chain_parts/read_back.py STRINGS.jsonl
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from superperm.kernel import tables                           # noqa: E402
from superperm.routes import _perm                            # noqa: E402


def read(s: str, n: int = 7) -> dict:
    """-> main_cycles (1-cycles of the main line), excursions [(own 1-cycles, level)] in the order they start"""
    t = tables(n)
    perms, place, index = _perm(n)
    lo = int(perms.min())
    arr = np.array([int(ch) - 1 + lo for ch in s])
    seq = [int(index[arr[i:i + n] @ place]) for i in range(len(arr) - n + 1) if len(set(arr[i:i + n].tolist())) == n]
    if len(seq) != t.n_perms or len(set(seq)) != t.n_perms:
        raise ValueError("not a string that passes every permutation once")
    pos = {p: i for i, p in enumerate(seq)}
    spans = []
    for i in range(len(seq) - 1):
        back = pos[int(t.w1[seq[i]])]
        if seq[i + 1] != int(t.w1[seq[i]]) and back > i + 1:
            spans.append((i + 1, back - 1))
    depth = np.zeros(len(seq), np.int32)
    for a, b in spans:
        depth[a:b + 1] += 1
    excursions = []
    for a, b in spans:
        own = {int(t.cyc[seq[i]]) for i in range(a, b + 1) if depth[i] == depth[a]}
        excursions.append((len(own), int(depth[a])))
    main = {int(t.cyc[seq[i]]) for i in range(len(seq)) if depth[i] == 0}
    return dict(main_cycles=len(main), excursions=excursions)


if __name__ == "__main__":
    for f in sys.argv[1:]:
        for x in open(f):
            r = json.loads(x)
            if r.get("string"):
                d = read(r["string"])
                sizes = collections.Counter(size for size, level in d["excursions"])
                print(len(r["string"]), "main line of", d["main_cycles"], "1-cycles; excursions by their own 1-cycles:",
                      dict(sorted(sizes.items())))
