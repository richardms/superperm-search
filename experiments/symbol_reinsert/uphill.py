"""Uphill moves of one symbol, then the fewest places of every other symbol (issue 182; Codex's idea in #183).

An uphill move puts the symbol z back with one copy more than the string has (at most one per gap), in a placement that
gives up at least one of z's own gaps: the new string is one letter longer and differs from the old one.  `moves` lists every
such placement (status "complete": the list is all of them, proved by the solver).  `second` then asks, for every
other symbol y, whether y can do with fewer copies in the new string (`reinsert.fewest`).  If one can, the two
steps together give another string of the old length, or a shorter one.

    python experiments/symbol_reinsert/uphill.py STRING_FILE [--symbols S] [--seconds T] [--limit K] [--moves-only]

prints one JSON line for each move (symbol, index, gaps given up, gaps added, the second step unless
--moves-only, the string) and then one line for each symbol (moves found, status, seconds).  At seven symbols the
list of moves takes up to a minute and each fewest() of the second step 10 to 40 seconds.
"""
from __future__ import annotations

import argparse
import json
import math
import time

import reinsert
from pysat.card import CardEnc, EncType
from pysat.solvers import Solver


def moves(s: str, z: str, limit: int = 1000, seconds: float = 600.0):
    """-> (list of (string, gaps given up, gaps added), status, seconds); status complete, count or time.
    Every normalized placement listed has exactly one copy more than s (other normalized placements with no
    more copies are what `reinsert.others` lists)."""
    t0 = time.time()
    symbols = sorted(set(s))
    W, own = reinsert.without(s, z)
    if s.count(z) != len(own):
        assert reinsert.count_permutations(s, len(symbols)) == math.factorial(len(symbols)), "own placement rejected"
    x, clauses, pool, missing = reinsert.model(W, symbols, z)
    if missing:
        return [], "impossible", 0.0
    solver = Solver(name="cadical195", bootstrap_with=clauses)
    assert solver.solve(assumptions=[x[g] if g in own else -x[g] for g in range(len(x))]), "own placement rejected"
    bound = s.count(z) + 1
    if bound > len(x):
        solver.delete()
        return [], "complete", round(time.time() - t0, 1)
    for c in CardEnc.equals(lits=x, bound=bound, top_id=pool.top, encoding=EncType.cardnetwrk).clauses:
        solver.add_clause(c)
    solver.add_clause([-x[g] for g in sorted(own)])  # some own gap is given up
    solver.set_phases([-v for v in x])
    out, status = [], "count"
    while len(out) < limit:
        r = reinsert._solve(solver, t0, seconds)
        if r is None or r is False:
            status = "time" if r is None else "complete"
            break
        mod = solver.get_model()
        gaps = {g for g in range(len(x)) if mod[x[g] - 1] > 0}
        t = reinsert.build(W, gaps, z)
        assert len(t) == len(s) + 1
        assert reinsert.count_permutations(t, len(symbols)) == math.factorial(len(symbols))
        out.append((t, sorted(own - gaps), sorted(gaps - own)))
        solver.add_clause([-x[g] if g in gaps else x[g] for g in range(len(x))])
    solver.delete()
    return out, status, round(time.time() - t0, 1)


def second(t: str, z: str, seconds: float = 600.0) -> dict:
    """reinsert.fewest of every symbol of t but z -> {y: result}; a shorter string is kept with its result."""
    out = {}
    for y in sorted(set(t) - {z}):
        r = reinsert.fewest(t, y, seconds)
        out[y] = {k: r[k] for k in ("own", "result", "seconds", "new_length", "string") if k in r}
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("string_file")
    p.add_argument("--symbols", default="")
    p.add_argument("--seconds", type=float, default=600.0)
    p.add_argument("--limit", type=int, default=1000)
    p.add_argument("--moves-only", action="store_true")
    a = p.parse_args(argv)
    s = "".join(open(a.string_file).read().split())
    for z in a.symbols or "".join(sorted(set(s))):
        found, status, secs = moves(s, z, a.limit, a.seconds)
        for i, (t, removed, added) in enumerate(found):
            line = dict(z=z, index=i, length=len(t), removed=removed, added=added)
            if not a.moves_only:
                line["second"] = second(t, z, a.seconds)
            print(json.dumps(line | dict(string=t)), flush=True)
        print(json.dumps(dict(z=z, moves=len(found), status=status, seconds=secs)), flush=True)


if __name__ == "__main__":
    main()
