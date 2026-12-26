"""The row/column flip: the smallest swap between two finishes, written down in closed form.

Take five symbols in a cyclic order (five gaps), two more symbols a and b, and one gap g0.  Put a and b into
the gaps: 30 1-cycles.  Lay out those with a and b in different gaps as a 5 x 5 grid (gap of a, gap of b).

    four loops "a hops while b sits in gap j" (j not g0): each brings in the column j of the grid (and the two
        1-cycles with a and b both in gap j) and hangs at the cell (a in g0, b in j);
    four loops "b hops while a sits in gap i" (i not g0): each brings in the row i (and the same two 1-cycles
        for gap i) and hangs at the cell (a in i, b in g0).

Both fours bring in the same 20 1-cycles: the 4 x 4 block away from g0.  So where a finish holds the first
four it may hold the second four instead, if the loops then still hang together as a tree (MainPath.tree).
There are 5,040 such flips (2,520 pairs); flips_of lists the ones that apply to a finish.

usage: flips.py FINISHES [CAP 20000]      close the finishes of every main path in the file under flips alone
"""
from __future__ import annotations

import collections
import itertools
import sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cross import MainPath, read  # noqa: E402
from superperm.kernel import tables  # noqa: E402
from superperm.routes import perm_id  # noqa: E402


@lru_cache(maxsize=None)
def all_flips(n: int = 7):
    """{(loop, hang) : [(the four (loop, hang) to take out, the four to put in), ...]} for every flip."""
    t = tables(n)

    def cyc(order):
        return int(t.cyc[perm_id(tuple(order), n)])

    def loop(sym, order):
        return int(t.tc[perm_id((sym, *order), n)])

    def put(rho, at):
        """the cyclic order rho with symbols put into gaps; at: {gap: [symbols in order]}"""
        out = []
        for k, r in enumerate(rho):
            out.append(r)
            out += at.get(k, [])
        return out

    base = int(min(int(x[0]) for x in t.tc_names))
    symbols = list(range(base, base + n))
    index = collections.defaultdict(list)
    for a, b in itertools.permutations(symbols, 2):
        rest = [s for s in symbols if s not in (a, b)]
        for tail in itertools.permutations(rest[1:]):
            rho = [rest[0], *tail]
            for g0 in range(n - 2):
                gaps = [g for g in range(n - 2) if g != g0]
                out = tuple(sorted((loop(a, put(rho, {j: [b]})), cyc(put(rho, {g0: [a], j: [b]}))) for j in gaps))
                into = tuple(sorted((loop(b, put(rho, {i: [a]})), cyc(put(rho, {i: [a], g0: [b]}))) for i in gaps))
                for item in out:
                    index[item].append((frozenset(out), frozenset(into)))
    return index


def flips_of(P: MainPath, T: dict) -> list[tuple[frozenset, frozenset]]:
    """The flips that apply to a finish (T: loop -> 1-cycle it hangs from) and leave a tree."""
    items, found, seen = set(T.items()), [], set()
    index = all_flips(P.n)
    for item in items:
        for out, into in index.get(item, ()):
            if out in seen or not out <= items:
                continue
            seen.add(out)
            g = (set(T) - {q for q, _ in out}) | {q for q, _ in into}
            if P.tree(g) is not None:
                found.append((out, into))
    return found


def close_flips(P: MainPath, finishes, cap: int = 20000) -> dict:
    """Every finish reached from the given ones by flips alone.  -> {frozenset of loops: tree}"""
    trees = {}
    for f in finishes:
        T = P.tree(f)
        if T is None:
            raise ValueError("a given finish is not a tree on this main path")
        trees[frozenset(int(q) for q in f)] = T
    queue = collections.deque(trees)
    while queue and len(trees) < cap:
        f = queue.popleft()
        for out, into in flips_of(P, trees[f]):
            g = frozenset((f - {q for q, _ in out}) | {q for q, _ in into})
            if g not in trees:
                trees[g] = P.tree(g)
                queue.append(g)
    return trees


if __name__ == "__main__":
    cap = int(sys.argv[2]) if len(sys.argv) > 2 else 20000
    for text, fins in sorted(read(sys.argv[1]).items(), key=lambda kv: (len(kv[0]), kv[0])):
        P = MainPath(text)
        given = {frozenset(f) for f in fins}
        trees = close_flips(P, fins, cap)
        print(text, "given", len(given), "after flips", len(trees), flush=True)
