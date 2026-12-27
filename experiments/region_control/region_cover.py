"""How small can a region be that turns string A into string B?  (issue 191)

A region re-solve frees every permutation of some 1-cycles and keeps the rest of the route as pieces that it may
join again in any order.  It can turn the route of A (its order of first occurrences) into the route of B only if
every step of A (two permutations next to each other in that order) that B's route does not take has a freed
permutation at one end.  So the fewest 1-cycles a re-solve must free to reach B's route is a smallest vertex cover of
those steps, taken over 1-cycles.  This is a lower bound for any region shape that reaches B's route; the regions of
`region.py` are grown at random and are larger still.  The count is about routes: a route can also spell a string
whose own order of first occurrences is another route (a permutation can turn up early, inside a join), so a
re-solve might reach the string B by another route with fewer 1-cycles freed.  (The joins of B must also have at most
`maxw` letters for `region.py` to find it; that is not checked here.)

    python experiments/region_control/region_cover.py near N TARGETS.txt QUERIES.txt OUT.jsonl
        every target in both directions and every relabelling (for N <= 5): the most shared steps and the fewest
        1-cycles, per query
    python experiments/region_control/region_cover.py pairs N TARGETS.txt QUERY.txt PAIRS.txt OUT.json
        the fewest 1-cycles over the (target line, relabelling) pairs that `nearest.cpp` listed
"""
from __future__ import annotations

import itertools
import json
import sys

from pysat.card import CardEnc, EncType
from pysat.solvers import Solver


def order(s: str, n: int) -> list:
    """The permutations of s in order of first occurrence."""
    seen, out = set(), []
    for i in range(len(s) - n + 1):
        w = s[i:i + n]
        if len(set(w)) == n and w not in seen:
            seen.add(w)
            out.append(w)
    return out


def steps(o: list) -> dict:
    return {o[i]: o[i + 1] for i in range(len(o) - 1)}


def one_cycle(p: str) -> str:
    return min(p[i:] + p[:i] for i in range(len(p)))


def relabel(o: list, m: dict) -> list:
    return ["".join(m[c] for c in p) for p in o]


def fewest(sa: dict, sb: dict, cap: int | None = None, with_set: bool = False):
    """The fewest 1-cycles that cover every step of sa that sb does not take; None if more than cap.
    With with_set=True: (that number, one such set of 1-cycles)."""
    edges = {tuple(sorted((one_cycle(p), one_cycle(q)))) for p, q in sa.items() if sb.get(p) != q}
    nodes = sorted({c for e in edges for c in e})
    var = {c: i + 1 for i, c in enumerate(nodes)}
    clauses = [[var[a]] if a == b else [var[a], var[b]] for a, b in edges]
    used, matched = set(), 0                 # a matching of steps: a lower bound on any cover
    for a, b in sorted(edges, key=lambda e: e[0] != e[1]):
        if a not in used and b not in used:
            used.update((a, b))
            matched += 1
    cap = len(nodes) if cap is None else min(cap, len(nodes))

    def fits(k):
        card = CardEnc.atmost([var[c] for c in nodes], bound=k, top_id=len(nodes), encoding=EncType.seqcounter)
        with Solver(name="cadical195", bootstrap_with=clauses + card.clauses) as s:
            if not s.solve():
                return None
            model = set(x for x in s.get_model() if x > 0)
            return {c for c in nodes if var[c] in model}

    if matched > cap:
        return None
    found = fits(cap)
    if found is None:
        return None
    lo, hi = matched, cap
    while lo < hi:
        mid = (lo + hi) // 2
        got = fits(mid)
        if got is not None:
            hi, found = mid, got
        else:
            lo = mid + 1
    if len(found) > lo:
        found = fits(lo)
    return (lo, found) if with_set else lo


def near(n: int, targets: list, query: str) -> dict:
    """Over every target, both directions and every relabelling: the most shared steps, the fewest 1-cycles."""
    sym = "123456789"[:n]
    oq = order(query, n)
    tsteps = []
    for t in targets:
        for u in (t, t[::-1]):
            tsteps.append(steps(order(u, n)))
    best_shared, best = -1, None
    for li, sb in enumerate(tsteps):
        for perm in itertools.permutations(sym):
            sa = steps(relabel(oq, dict(zip(sym, perm))))
            shared = sum(1 for p, q in sa.items() if sb.get(p) == q)
            best_shared = max(best_shared, shared)
            if best is not None and len(oq) - 1 - shared > 2 * n * best["fewest"]:
                continue                     # a freed 1-cycle covers at most 2n steps: no better here
            k = fewest(sa, sb, None if best is None else best["fewest"] - 1)
            if k is not None:
                best = dict(fewest=k, target=li // 2, reversed=li % 2 == 1, relabel="".join(perm), shared=shared)
    return dict(length=len(query), steps=len(oq) - 1, most_shared=best_shared, **best)


def main(argv):
    if argv[0] == "near":
        n, tpath, qpath, out = int(argv[1]), argv[2], argv[3], argv[4]
        targets = [x.strip() for x in open(tpath) if x.strip()]
        with open(out, "w") as fh:
            for i, q in enumerate(x.strip() for x in open(qpath) if x.strip()):
                fh.write(json.dumps(dict(index=i, **near(n, targets, q))) + "\n")
                fh.flush()
    elif argv[0] == "pairs":
        n, tpath, qpath, ppath, out = int(argv[1]), argv[2], argv[3], argv[4], argv[5]
        targets = [x.strip() for x in open(tpath) if len(x.strip()) >= n]
        query = next(x.strip() for x in open(qpath) if x.strip())
        perms = list(itertools.permutations("123456789"[:n]))
        pairs = sorted((tuple(map(int, x.split()[2:5])) for x in open(ppath) if x.startswith("pair")),
                       key=lambda t: -t[2])
        oq = order(query, n)
        best, done = None, 0
        for li, r, shared in pairs:
            if best is not None and len(oq) - 1 - shared > 2 * n * best["fewest"]:
                continue
            sa = steps(relabel(oq, dict(zip("123456789"[:n], perms[r]))))
            k = fewest(sa, steps(order(targets[li], n)), None if best is None else best["fewest"] - 1)
            done += 1
            if k is not None:
                best = dict(fewest=k, target=li, relabel="".join(perms[r]), shared=shared)
        json.dump(dict(length=len(query), steps=len(oq) - 1, pairs=len(pairs), min_shared=min(p[2] for p in pairs),
                       computed=done, **best), open(out, "w"), indent=1)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
