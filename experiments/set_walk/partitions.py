"""A cross-check of `rewalk.fewest_links` on one set: list EVERY partition into the fewest rows, one by one.

    python experiments/set_walk/partitions.py ROUTE OUT.json [PROCS]

1. Rows that can be part of a partition with the fewest rows: the linear program of the partition with the row
   forced must still reach the fewest number.
2. Every partition of the set into such rows (exact cover, depth first).
3. For each partition a quick upper bound of the rows that can be followed by a three-letter join: a matching of
   row ends to row beginnings in which a whole 2-cycle may be left and entered at any of its six 1-cycles.
4. For the partitions that the quick bound leaves open: the exact number for that partition (one entry for each
   whole 2-cycle, rings of rows allowed), with the same model as `fewest_links` but the rows fixed.

The smallest number over all partitions must be the one `fewest_links(S, fewest rows)` gives.
"""
from __future__ import annotations

import collections
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from rewalk import N, _graph, _solve_quietly, cost_of, lay, rows_in, steps  # noqa: E402
from superperm.perms import all_perms  # noqa: E402


def _blocks(S):
    """{(set of 1-cycles, hopping symbol): [(entry, entry of the last 1-cycle)]}; a whole 2-cycle has six choices."""
    cyc, _, _ = _graph()
    P = all_perms(N)
    out = collections.defaultdict(list)
    for p, run in rows_in(S):
        out[(frozenset(int(cyc[q]) for q in run), int(P[p][-1]) + 1)].append((p, run[-1]))
    return out


def usable_rows(S):
    """(fewest rows, rows that are in some partition with the fewest rows by the linear program)."""
    from ortools.linear_solver import pywraplp

    S = sorted({int(c) for c in S})
    blocks = list(_blocks(S))
    s = pywraplp.Solver.CreateSolver("GLOP")
    y = [s.NumVar(0, 1, "") for _ in blocks]
    cover = collections.defaultdict(list)
    for i, (b, h) in enumerate(blocks):
        for c in b:
            cover[c].append(y[i])
    for c in S:
        s.Add(sum(cover[c]) == 1)
    s.Minimize(sum(y))
    s.Solve()
    base = s.Objective().Value()
    good = []
    for i in [i for i in range(len(blocks)) if y[i].reduced_cost() <= 1e-7]:
        y[i].SetLb(1.0)
        s.Solve()
        if s.Objective().Value() <= base + 1e-6:
            good.append(blocks[i])
        y[i].SetLb(0.0)
    return round(base), good


def partitions(S, rows, target: int, limit: int | None = None):
    """Every way to cover S exactly with `target` of the rows (each a (set, symbol)); as tuples of indices.
    None if there are more than `limit`."""
    S = sorted({int(c) for c in S})
    of = collections.defaultdict(list)
    for i, (b, h) in enumerate(rows):
        for c in b:
            of[c].append(i)
    covered, chosen, out = set(), [], []
    sys.setrecursionlimit(10000)

    class TooMany(Exception):
        pass

    def rec():
        if len(covered) == len(S):
            if len(chosen) == target:
                out.append(tuple(chosen))
                if limit is not None and len(out) > limit:
                    raise TooMany
            return
        if len(chosen) >= target:
            return
        opts = None
        for c in S:
            if c in covered:
                continue
            o = [i for i in of[c] if not (rows[i][0] & covered)]
            if opts is None or len(o) < len(opts):
                opts = o
                if len(o) <= 1:
                    break
        for i in opts:
            covered.update(rows[i][0])
            chosen.append(i)
            rec()
            chosen.pop()
            covered.difference_update(rows[i][0])

    try:
        rec()
    except TooMany:
        return None
    return out


def can_follow(options):
    """C[i] = rows that can come after row i by a three-letter join, for some entry of each (i itself if the end of
    the row can be joined to its own beginning)."""
    cyc, w1i, _ = _graph()
    three = [tab for code, extra, tab in steps(False) if extra == 0]
    entry_of = collections.defaultdict(set)
    for i, o in enumerate(options):
        for p, last in o:
            entry_of[p].add(i)
    C = [set() for _ in options]
    for i, o in enumerate(options):
        for p, last in o:
            for tab in three:
                q = int(tab[int(w1i[last])])
                C[i].update(j for j in entry_of.get(q, ()) if j != i or (q == p and cyc[p] != cyc[last]))
    return C


def most_followed(part, C) -> int:
    """Upper bound of the rows of the partition that are followed by a three-letter join (a matching)."""
    inside = set(part)
    adj = {r: [t for t in C[r] if t in inside] for r in part}
    match = {}

    def augment(r, seen):
        for t in adj[r]:
            if t not in seen:
                seen.add(t)
                if t not in match or augment(match[t], seen):
                    match[t] = r
                    return True
        return False

    return sum(1 for r in part if augment(r, set()))


def links_of(part, options) -> int:
    """The fewest links that are not three-letter joins for this partition (one entry a whole 2-cycle, rings allowed).

    As in `rewalk.fewest_links` a row may also close on itself (its end joined to its own beginning): the lemma of
    docs/set_walk.md needs that, because a main path may leave the end of a row for an earlier piece of the same row.
    """
    from ortools.linear_solver import pywraplp

    cyc, w1i, _ = _graph()
    three = [tab for code, extra, tab in steps(False) if extra == 0]
    s = pywraplp.Solver.CreateSolver("HIGHS")
    o = {(a, i): s.BoolVar("") for a, r in enumerate(part) for i in range(len(options[r]))}
    entry = collections.defaultdict(list)
    for a, r in enumerate(part):
        s.Add(sum(o[a, i] for i in range(len(options[r]))) == 1)
        for i, (p, last) in enumerate(options[r]):
            entry[p].append((a, i))
    out, into = collections.defaultdict(list), collections.defaultdict(list)
    for a, r in enumerate(part):
        for i, (p, last) in enumerate(options[r]):
            for tab in three:
                for b, j in entry.get(int(tab[int(w1i[last])]), ()):
                    if b != a or (j == i and cyc[p] != cyc[last]):
                        v = s.BoolVar("")
                        out[a, i].append(v)
                        into[b, j].append(v)
    ends = []
    for a, r in enumerate(part):
        e, b = s.BoolVar(""), s.BoolVar("")
        ends.append(e)
        s.Add(sum(v for i in range(len(options[r])) for v in out[a, i]) + e == 1)
        s.Add(sum(v for i in range(len(options[r])) for v in into[a, i]) + b == 1)
        for i in range(len(options[r])):
            if out[a, i]:
                s.Add(sum(out[a, i]) <= o[a, i])
            if into[a, i]:
                s.Add(sum(into[a, i]) <= o[a, i])
    s.Add(sum(ends) >= 1)
    s.Minimize(sum(ends) - 1)
    assert _solve_quietly(s) == 0
    return int(round(s.Objective().Value()))


def _job(args):
    part, options = args
    return links_of(part, options)


if __name__ == "__main__":
    route, out = sys.argv[1], sys.argv[2]
    procs = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    k = lay(route, N, 0)
    S, known = sorted(set(k.cycles)), cost_of(route)
    t0 = time.time()
    base, good = usable_rows(S)
    by = _blocks(S)
    options = [by[g] for g in good]
    parts = partitions(S, good, base)
    C = can_follow(options)
    quick = collections.Counter()
    left = []
    room = known - 1 - base                      # links that are not three-letter joins a better walk may have
    for part in parts:
        other = base - 1 - most_followed(part, C)
        quick[other] += 1
        if other <= room:
            left.append(part)
    with Pool(procs) as pool:
        exact = collections.Counter(pool.imap_unordered(_job, [(p, options) for p in left], chunksize=8))
    line = {"route": route, "size": len(S), "cost": known, "fewest_rows": base, "rows_in_such_partitions": len(good),
            "rows_by_symbol": sorted(collections.Counter(h for b, h in good).items()),
            "partitions": len(parts), "room": room, "quick_bound": sorted(quick.items()),
            "left_open_by_quick_bound": len(left), "exact_for_those": sorted(exact.items()),
            "fewest_links": min(list(exact) + [o for o in quick if o > room]), "seconds": round(time.time() - t0, 1)}
    json.dump(line, open(out, "w"), indent=1)
    print(json.dumps(line))
