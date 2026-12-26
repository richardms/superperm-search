"""Read a finished string as a rule: which symbol hops in the loop that brings each 1-cycle in.

usage: read_rules.py STRINGS.txt [MORE.txt ...]
For every string of the kernel-and-loops kind: its main path, and the share of its 1-cycles off the main path
that the best rule of the simple kind explains ("one symbol never hops; the hopping symbol is read off the
symbol right after it, or right before it").  100% means the loops are given by that rule alone.
"""
from __future__ import annotations

import collections
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from superperm.corpus import decode
from superperm.routes import lay
from rulefit import N, REP, T


def parents(text: str, loops, start=0) -> dict:
    """1-cycle off the main path -> the symbol that hops in the loop that brings it in."""
    reached = set(lay(text, N, start).cycles)
    todo, par = set(loops), {}
    while todo:
        progress = False
        for q in list(todo):
            members = [int(c) for c in T.tc_cycles[q]]
            hung = [c for c in members if c in reached]
            if len(hung) == 1:
                for c in members:
                    if c != hung[0]:
                        par[c] = int(T.tc_names[q][0])
                        reached.add(c)
                todo.discard(q)
                progress = True
        assert progress, "the loops do not form a tree on this main path"
    return par


def best_rule(par: dict):
    """-> (1-cycles explained, still symbol, side, table {neighbour: hopping symbol})."""
    best = None
    for s in range(N):
        for side in (1, -1):
            tab = collections.defaultdict(collections.Counter)
            for c, x in par.items():
                o = [int(a) for a in REP[c]]
                tab[o[(o.index(s) + side) % N]][x] += 1
            # Neither the still symbol nor its neighbour may hop. Include legal
            # choices with zero votes so the table is defined even for unseen b.
            table = {b: max((x for x in range(N) if x not in (s, b)), key=tab[b].__getitem__)
                     for b in range(N) if b != s}
            agree = sum(tab[b][x] for b, x in table.items())
            if best is None or agree > best[0]:
                best = (agree, s, side, table)
    return best


if __name__ == "__main__":
    for path in sys.argv[1:]:
        for line in open(path):
            s = line.strip()
            if not s:
                continue
            d = decode(s, N)
            if d is None:
                print(len(s), "not a main path with whole loops (or joins the old decoder does not read)")
                continue
            text = d[0].replace("-", "[4321]")
            par = parents(text, d[1])
            agree, still, side, table = best_rule(par)
            print(len(s), text, "| loops", len(d[1]), "| explained %d of %d (%.0f%%)" % (agree, len(par), 100 * agree / len(par)),
                  "| still symbol", still + 1, "after" if side == 1 else "before", "| hops",
                  {b + 1: x + 1 for b, x in table.items()}, flush=True)
