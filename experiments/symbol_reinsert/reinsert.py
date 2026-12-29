"""Take one symbol out of a superpermutation and put it back in the fewest places (exact, with a SAT solver).

Issue 182.  W is the string without the symbol z.  Every gap of W (gap g is the place before W[g], g = 0 ..
len(W)) gets a variable "z stands here".  A permutation with z at place k (k = 0 .. n-1) is an arrangement A of
the other n-1 symbols with z put in at k, and an occurrence of A at W[i .. i+n-2] gives it exactly when z stands
in gap i+k and in no other gap inside the occurrence (the gaps i+1 .. i+n-2).  Every permutation must be given by
some occurrence. Adjacent copies of z can be collapsed to one without losing any permutation, so the Boolean
gap domain suffices for minimum-length searches. A cardinality constraint then asks for fewer copies of z than
the string has (`fewest`), or for no more copies placed otherwise (`others`). Both answers are proofs: "optimal"
means that no placement with fewer copies exists, "complete" that every other normalized placement (one z per
gap) with no more copies was listed.

    python experiments/symbol_reinsert/reinsert.py fewest STRING_FILE [SYMBOLS [SECONDS]]
    python experiments/symbol_reinsert/reinsert.py others STRING_FILE [SYMBOLS [SECONDS [COUNT]]]
    python experiments/symbol_reinsert/reinsert.py fewer STRING_FILE [SYMBOLS [SECONDS [COUNT]]]

`fewer` (issue 287) lists every normalized placement with fewer copies than the string has, up to COUNT, and says
whether one with two copies fewer exists ("two_fewer": "no" is a proof, "yes" or "open").

STRING_FILE holds one string (white space is ignored); SYMBOLS defaults to every symbol of the string.  One JSON
line is printed for each symbol.  At seven symbols a case takes 10 to 20 seconds; at eight about 3 GB of memory
and 10 to 20 minutes.
"""
from __future__ import annotations

import itertools
import json
import math
import sys
import time

from pysat.card import CardEnc, EncType
from pysat.formula import IDPool
from pysat.solvers import Solver


def without(s: str, z: str):
    """-> (W, the set of gaps of W in which s has z)."""
    W, own = [], set()
    for c in s:
        if c == z:
            own.add(len(W))
        else:
            W.append(c)
    return "".join(W), own


def model(W: str, symbols, z: str):
    """-> (gap variables, clauses, pool, number of permutations that no occurrence can give)."""
    n = len(symbols)
    m = n - 1
    pool = IDPool()
    x = [pool.id(("x", g)) for g in range(len(W) + 1)]
    occ = {}
    for i in range(len(W) - m + 1):
        a = W[i:i + m]
        if len(set(a)) == m:
            occ.setdefault(a, []).append(i)
    others = sorted(set(symbols) - {z})
    clauses, missing = [], 0
    for a in itertools.permutations(others):
        a = "".join(a)
        for k in range(n):
            terms = []
            for i in occ.get(a, []):
                t = pool.id(("t", i, k))
                terms.append(t)
                clauses.append([-t, x[i + k]])
                clauses.extend([-t, -x[i + j]] for j in range(1, m) if j != k)
            missing += not terms
            clauses.append(terms)
    return x, clauses, pool, missing


def build(W: str, gaps, z: str) -> str:
    return "".join((z if g in gaps else "") + (W[g] if g < len(W) else "") for g in range(len(W) + 1))


def count_permutations(t: str, n: int) -> int:
    return len({t[i:i + n] for i in range(len(t) - n + 1) if len(set(t[i:i + n])) == n})


def _solver(s, z, bound, seconds):
    symbols = sorted(set(s))
    W, own = without(s, z)
    if s.count(z) != len(own):
        # SAT checks the collapsed placement; the input itself must also work.
        assert count_permutations(s, len(symbols)) == math.factorial(len(symbols)), "own placement rejected"
    x, clauses, pool, missing = model(W, symbols, z)
    info = dict(z=z, n=len(symbols), length=len(s), W=len(W), own=s.count(z), variables=pool.top,
                clauses=len(clauses))
    if missing:
        return None, info | dict(result="impossible", missing=missing), W, own, x
    solver = Solver(name="cadical195", bootstrap_with=clauses)
    assert solver.solve(assumptions=[x[g] if g in own else -x[g] for g in range(len(x))]), "own placement rejected"
    for c in CardEnc.atmost(lits=x, bound=bound, top_id=pool.top, encoding=EncType.cardnetwrk).clauses:
        solver.add_clause(c)
    solver.set_phases([-v for v in x])
    return solver, info, W, own, x


def _solve(solver, t0, seconds):
    r = None
    while r is None and time.time() - t0 < seconds:
        solver.conf_budget(100_000)
        r = solver.solve_limited()
    return r


def fewest(s: str, z: str, seconds: float = 600.0) -> dict:
    """Is there a placement of z with fewer copies than s has?  result: optimal (no: proved), shorter (yes: the
    string is given and checked), open (time ran out) or impossible (some permutation has no occurrence)."""
    t0 = time.time()
    solver, info, W, own, x = _solver(s, z, s.count(z) - 1, seconds)
    if solver is None:
        return info
    r = _solve(solver, t0, seconds)
    info |= dict(seconds=round(time.time() - t0, 1), conflicts=solver.accum_stats().get("conflicts", 0))
    if r is None:
        info["result"] = "open"
    elif r is False:
        info["result"] = "optimal"
    else:
        mod = solver.get_model()
        t = build(W, {g for g in range(len(x)) if mod[x[g] - 1] > 0}, z)
        assert count_permutations(t, info["n"]) == math.factorial(info["n"])
        info |= dict(result="shorter", new_length=len(t), string=t)
    solver.delete()
    return info


def others(s: str, z: str, count: int = 20, seconds: float = 600.0):
    """Other normalized placements of z with no more copies than s has.  -> (strings, status, info);
    status complete (the list is every normalized one, proved), count (count reached) or time."""
    t0 = time.time()
    solver, info, W, own, x = _solver(s, z, s.count(z), seconds)
    if solver is None:
        return [], info["result"], info
    if build(W, own, z) == s:
        solver.add_clause([-x[g] if g in own else x[g] for g in range(len(x))])
    out, status = [], "count"
    while len(out) < count:
        r = _solve(solver, t0, seconds)
        if r is None or r is False:
            status = "time" if r is None else "complete"
            break
        mod = solver.get_model()
        gaps = {g for g in range(len(x)) if mod[x[g] - 1] > 0}
        t = build(W, gaps, z)
        assert count_permutations(t, info["n"]) == math.factorial(info["n"])
        out.append(t)
        solver.add_clause([-x[g] if g in gaps else x[g] for g in range(len(x))])
    info |= dict(seconds=round(time.time() - t0, 1), conflicts=solver.accum_stats().get("conflicts", 0))
    solver.delete()
    return out, status, info


def fewer(s: str, z: str, count: int = 20, seconds: float = 600.0):
    """Every normalized placement of z with fewer copies than s has (at most count of them; issue 287), and whether
    one with two copies fewer exists.  -> (strings, status, info); status complete (the list is every normalized
    one, proved), count (count reached) or time; info["two_fewer"]: "no" (proved), "yes" or "open"."""
    t0 = time.time()
    solver, info, W, own, x = _solver(s, z, s.count(z) - 1, seconds)
    if solver is None:
        return [], info["result"], info
    out, status = [], "count"
    while len(out) < count:
        r = _solve(solver, t0, seconds)
        if r is None or r is False:
            status = "time" if r is None else "complete"
            break
        mod = solver.get_model()
        gaps = {g for g in range(len(x)) if mod[x[g] - 1] > 0}
        t = build(W, gaps, z)
        assert count_permutations(t, info["n"]) == math.factorial(info["n"])
        out.append(t)
        solver.add_clause([-x[g] if g in gaps else x[g] for g in range(len(x))])
    solver.delete()
    two = "no"
    if s.count(z) >= 2:
        solver, _, _, _, _ = _solver(s, z, s.count(z) - 2, seconds)
        r = _solve(solver, time.time(), seconds)
        two = {None: "open", False: "no", True: "yes"}[r]
        solver.delete()
    info |= dict(seconds=round(time.time() - t0, 1), two_fewer=two)
    return out, status, info


def main(argv):
    what, path = argv[0], argv[1]
    s = "".join(open(path).read().split())
    symbols = argv[2] if len(argv) > 2 and argv[2] else "".join(sorted(set(s)))
    seconds = float(argv[3]) if len(argv) > 3 else 600.0
    for z in symbols:
        if what == "fewest":
            print(json.dumps(fewest(s, z, seconds)), flush=True)
        elif what == "fewer":
            out, status, info = fewer(s, z, int(argv[4]) if len(argv) > 4 else 20, seconds)
            print(json.dumps(info | dict(status=status, fewer=out)), flush=True)
        else:
            out, status, info = others(s, z, int(argv[4]) if len(argv) > 4 else 20, seconds)
            print(json.dumps(info | dict(status=status, others=out)), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
