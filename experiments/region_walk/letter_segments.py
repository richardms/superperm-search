"""Richard's letter-order segments (issue 235): each segment of a string re-solved with the region model.

For a set S of letters, the letters of S stand in the same cyclic order in every rotation of a permutation, so each
1-cycle has one cyclic order of S.  The (|S| - 1)! cyclic orders cut the 1-cycles into segments of equal size, and a
2-cycle that carries a letter outside S stays whole inside one segment (Richard's idea of 11 December).  At seven
symbols and |S| = 4: 35 sets, 6 orders, 210 segments of 120 1-cycles; each set keeps 360 of the 840 2-cycles whole.

    python experiments/region_walk/letter_segments.py bound STRINGS A TARGET OUT.jsonl [--k 4] [--sets 2356,...]
        [--two-within D]
    python experiments/region_walk/letter_segments.py solve STRINGS A TARGET SECONDS OUT.jsonl [--k 4]
        [--sets 2356,...] [--only S:ORDER,...] [--card kmtotalizer]

STRINGS is "published" (the 98 published classes of 5,905) or a file of strings, numbered as
`family_relink.family`; A is the number of the string.  `bound` gives each segment's region model (issues 191 and
197: the freed 1-cycles' permutations, the kept pieces and a dummy node, joins of at most 4 letters) and its
Lagrangian bound (issue 206), without SAT.  An answer "proved" (the bound above the budget of TARGET letters)
proves that no string of at most TARGET letters differs from the string only inside the segment.  With
`--two-within D`, where that bound stays within D letters of the budget, the bound is computed again with the node
sets of the whole 2-cycles as well (`lagrange.exit_sets(two=True)`).  `solve` re-solves each segment as
`lagrange_sweep.one` does: the bound, then SAT for at most SECONDS (`--card` needs the option of pull request 231).

One line per segment: `a`, `a_sha`, `S`, `order`, `cycles`, `kept` (pieces of the string the segment leaves),
`target`, `k`, and for `bound`: `nodes`, `budget`, `own` (letters the string's own joins take), `joins` (of the
model), `by` ("joins", "assignment", "lagrange" or null), `bound`, `proved`, `sets`, `steps`, `seconds` and, where
computed, `two` (the same fields with whole 2-cycles); for `solve`: `seconds_limit`, `card` and the fields of
`lagrange_sweep.one`.  Segments already in OUT are skipped; every line of OUT must hold the same settings.
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import family_relink as FR  # noqa: E402
import lagrange_sweep as LS  # noqa: E402
import region_novel as N  # noqa: E402
import region_relink as RL  # noqa: E402

R, L = N.R, N.L
SYM = "123456789"


def order(cycle: str, S) -> str:
    """The cyclic order of the letters of S in the 1-cycle (or permutation) `cycle`, read from the least of them."""
    t = [x for x in cycle if x in S]
    i = t.index(min(S))
    return "".join(t[i:] + t[:i])


def segments(S, cycles) -> dict:
    """{cyclic order of S: the 1-cycles of `cycles` with that order}."""
    seg = {}
    for c in cycles:
        seg.setdefault(order(c, S), set()).add(c)
    return dict(sorted(seg.items()))


def letter_sets(n: int, k: int) -> list:
    return ["".join(x) for x in itertools.combinations(SYM[:n], k)]


def model(route: list, free: set, target: int, maxw: int = 4):
    """The region model of `region_novel.novel`: (nodes, joins {(u, v): letters}, budget, own)."""
    n = len(route[0])
    nodes = R.pieces(route, free)
    m = len(nodes)
    inner = sum(R.weight(p, q) for nd in nodes for p, q in zip(nd, nd[1:]))
    budget = target - n - inner
    by_entry = {}
    for v, nd in enumerate(nodes):
        by_entry.setdefault(nd[0], []).append(v)
    w_of = {}
    for u, nd in enumerate(nodes):
        p = nd[-1]
        for k in range(1, min(maxw, budget - (m - 2)) + 1):
            for tail in itertools.permutations(p[:k]):
                q = p[k:] + "".join(tail)
                if R.weight(p, q) == k:
                    for v in by_entry.get(q, []):
                        if v != u:
                            w_of[(u, v)] = k
    for v in range(m):
        w_of[(m, v)] = w_of[(v, m)] = 0
    own = len(R.string_of(route)) - n - inner
    return nodes, w_of, budget, own


def bound(route: list, free: set, target: int, two: bool = False, maxw: int = 4) -> dict:
    """The region model's bounds in the order `region_novel.novel` takes them: too few letters for the joins, the
    assignment bound, then the Lagrangian bound (with whole 2-cycles too if `two`)."""
    t0 = time.time()
    nodes, w_of, budget, own = model(route, free, target, maxw)
    m = len(nodes)
    row = dict(nodes=m, budget=budget, own=own, joins=len(w_of) - 2 * m)
    if budget < m - 1:
        return dict(row, by="joins", bound=None, proved=True, sets=0, steps=0, seconds=round(time.time() - t0, 2))
    huge = 10 ** 6
    cost = [[huge] * (m + 1) for _ in range(m + 1)]
    for (u, v), k in w_of.items():
        cost[u][v] = k
    value = R.assignment(cost)[0]
    if value > budget:
        return dict(row, by="assignment", bound=value, proved=True, sets=0, steps=0,
                    seconds=round(time.time() - t0, 2))
    lb = L.bound(m, w_of, budget, L.exit_sets(nodes, free, two=two), stop=own if own <= budget else None)
    return dict(row, by="lagrange" if lb["proved"] else None, bound=round(lb["bound"], 6), proved=lb["proved"],
                sets=lb["sets"], steps=lb["steps"], seconds=round(time.time() - t0, 2))


def _strings(name: str) -> list:
    return RL.published() if name == "published" else FR.family(name)


def _done(out: str, settings: dict) -> set:
    done = set()
    if Path(out).exists():
        for x in open(out):
            r = json.loads(x)
            other = [(k, r.get(k), v) for k, v in settings.items() if r.get(k) != v]
            if other:
                raise SystemExit(f"{out} holds a line with other settings (field, in the file, asked): {other}")
            done.add((r["S"], r["order"]))
    return done


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="mode", required=True)
    for mode in ("bound", "solve"):
        p = sub.add_parser(mode)
        p.add_argument("strings")
        p.add_argument("a", type=int)
        p.add_argument("target", type=int)
        if mode == "solve":
            p.add_argument("seconds", type=float)
        p.add_argument("out")
        p.add_argument("--k", type=int, default=4)
        p.add_argument("--sets", default="", help="comma-separated letter sets (default: every set of k letters)")
        if mode == "bound":
            p.add_argument("--two-within", type=float, default=None)
        else:
            p.add_argument("--only", default="", help="S:ORDER pairs, comma-separated")
            p.add_argument("--card", default="mtotalizer")
    a = ap.parse_args(argv)
    keys = _strings(a.strings)
    s = keys[a.a]
    n = len(set(s))
    route = R.route_of(s, n)
    assert R.string_of(route) == s, "the string must spell its own order of first occurrences"
    cycles = sorted(R.neighbours(n))
    sets = a.sets.split(",") if a.sets else letter_sets(n, a.k)
    assert all(len(S) == a.k and len(set(S)) == a.k and set(S) <= set(SYM[:n]) for S in sets)
    only = [tuple(x.split(":")) for x in a.only.split(",") if x] if a.mode == "solve" else []
    if only:
        sets = sorted({S for S, _ in only})
    settings = dict(a=a.a, a_sha=RL.sha(s), target=a.target, k=a.k)
    if a.mode == "bound":
        settings["two_within"] = a.two_within
    else:
        settings.update(seconds_limit=a.seconds, card=a.card)
    done = _done(a.out, settings)
    with open(a.out, "a") as fh:
        for S in sets:
            for lab, free in segments(set(S), cycles).items():
                if (S, lab) in done or (only and (S, lab) not in only):
                    continue
                kept = sum(1 for nd in R.pieces(route, free) if R.one_cycle(nd[0]) not in free)
                head = dict(settings, S=S, order=lab, cycles=len(free), kept=kept)
                if a.mode == "bound":
                    row = bound(route, free, a.target)
                    if (a.two_within is not None and not row["proved"]
                            and row["budget"] - row["bound"] < a.two_within):
                        row["two"] = bound(route, free, a.target, two=True)
                else:
                    kw = {} if a.card == "mtotalizer" else {"card": a.card}
                    row = LS.one(route, free, a.target, a.seconds, **kw)
                fh.write(json.dumps(dict(head, **row)) + "\n")
                fh.flush()


if __name__ == "__main__":
    main()
