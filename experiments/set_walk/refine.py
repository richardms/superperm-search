"""The partitions of a set into a given number of rows that the lemma of docs/set_walk.md does not rule out.

`ring_partitions(S, R, most)`   every partition into exactly R rows in which all but `most` + 1 rows can be followed
                                 by a three-letter join when rings of rows are allowed: the model of
                                 `rewalk.fewest_links`, solved again and again with one more constraint for each
                                 partition found, until none is left.

    python experiments/set_walk/refine.py ROUTE [MOST]      # for the fewest rows of the set of ROUTE; MOST defaults
                                                             # to what the cost of ROUTE less one allows
"""
from __future__ import annotations

import collections
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from rewalk import N, _row_model, _solve_quietly, cost_of, lay, least_rows  # noqa: E402


def ring_partitions(cycles, rows_total: int, most: int, limit: int = 5000, seconds: float = 600.0, threads: int = 4,
                    budget: float | None = None, first: int = 3, known=()):
    """(partitions, complete): every partition into `rows_total` rows with at most `most` rows, beyond one, that
    are not followed by a three-letter join (rings of rows allowed).  A partition is a list of rows (entry
    permutation, entries of its 1-cycles); a whole 2-cycle is given with the entry the model chose.
    `complete` is False if the limit or the time stopped the list (`seconds` for one run of the solver, `budget`
    for all of them together).

    One run of the whole model for each partition would take half a minute each.  So after the `first` few:
    the rows that all partitions found so far share are fixed, which leaves a small model that lists the other
    partitions with those rows quickly; then the whole model is asked once for a partition WITHOUT one of the
    shared rows.  If there is none the list is complete; if there is one, fewer rows are shared and both steps
    are repeated.

    `known`: partitions to begin with, for example the rows of the main paths on file (the solver can need
    minutes to find a second partition that a known main path shows at once).  Each is checked with the model
    and left out if it does not fit.
    """
    t0 = time.time()

    def build():
        s, rows, y, links, first_, last = _row_model(cycles, rows_total, False, most, seconds, threads)
        s.Objective().Clear()                     # any partition within `most` will do: nothing to minimise
        return s, rows, y

    whole, rows, y = build()
    same = collections.defaultdict(list)          # a whole 2-cycle is six rows with the same states
    for i, (p, run) in enumerate(rows):
        same[frozenset(run)].append(i)
    out, blocks_of = [], []

    def solve(s, yy):
        left = seconds if budget is None else min(seconds, budget - (time.time() - t0))
        if left <= 1:
            return None
        s.SetTimeLimit(int(left * 1000))
        r = _solve_quietly(s)
        if r == 2:                                # infeasible
            return []
        if r != 0:
            return None
        return [i for i in range(len(rows)) if yy[i].solution_value() > 0.5]

    def forbid(s, yy, blocks):
        s.Add(sum(yy[j] for k in blocks for j in same[k]) <= rows_total - 1)

    def keep(chosen):
        blocks = frozenset(frozenset(rows[i][1]) for i in chosen)
        out.append([rows[i] for i in chosen])
        blocks_of.append(blocks)
        return blocks

    for part in known:
        blocks = frozenset(frozenset(int(q) for q in run) for _, run in part)
        if len(blocks) != rows_total or blocks in blocks_of or any(k not in same for k in blocks):
            continue
        one, _, y1 = build()
        for k in blocks:
            one.Add(sum(y1[j] for j in same[k]) == 1)
        chosen = solve(one, y1)                   # are at most `most` links missing in it?
        if chosen is None:
            return out, False
        if chosen:
            forbid(whole, y, keep(chosen))
    while len(out) < max(first, 1):
        chosen = solve(whole, y)
        if chosen is None:
            return out, False
        if not chosen:
            return out, True
        forbid(whole, y, keep(chosen))
    shared = frozenset.intersection(*blocks_of)
    while True:
        small, _, y2 = build()                    # the partitions that have all the shared rows
        for k in shared:
            small.Add(sum(y2[j] for j in same[k]) == 1)
        for blocks in blocks_of:
            forbid(small, y2, blocks)
        while True:
            if len(out) >= limit:
                return out, False
            chosen = solve(small, y2)
            if chosen is None:
                return out, False
            if not chosen:
                break
            forbid(small, y2, keep(chosen))
        whole.Add(sum(y[j] for k in shared for j in same[k]) <= len(shared) - 1)
        chosen = solve(whole, y)                  # a partition without one of the shared rows?
        if chosen is None:
            return out, False
        if not chosen:
            return out, True
        shared = shared & keep(chosen)


if __name__ == "__main__":
    route = sys.argv[1]
    S = sorted(set(lay(route, N, 0).cycles))
    base, proved = least_rows(S)
    most = int(sys.argv[2]) if len(sys.argv) > 2 else cost_of(route) - 1 - base
    t0 = time.time()
    parts, complete = ring_partitions(S, base, most)
    print(json.dumps({"route": route, "size": len(S), "cost": cost_of(route), "least_rows": base,
                      "least_rows_proved": proved, "most": most, "partitions": len(parts), "list_complete": complete,
                      "rows_of_each": [sorted(len(run) for p, run in part) for part in parts][:5],
                      "seconds": round(time.time() - t0, 1)}))
