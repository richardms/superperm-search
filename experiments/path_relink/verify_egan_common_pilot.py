"""Optional independent PySAT verification of the fixed-fragment pilot (#202).

Uses explicit degree constraints, additional-letter cardinality and lazy
subtour clauses, not the CP-SAT circuit or assignment/arc bounds.
Rebuilds the nodes directly from the shared directed step set.
"""
import argparse
import json
from time import monotonic

from pysat.card import CardEnc, EncType
from pysat.formula import IDPool
from pysat.solvers import Solver

from superperm.corpus import canonical
from experiments.path_relink.egan_common_pilot import ROOT, fingerprint


def route(w, n=7):
    return list(dict.fromkeys(w[i:i+n] for i in range(len(w)-n+1)
                              if len(set(w[i:i+n])) == n))


def gap(a, b):
    n = len(a)
    return n-max(k for k in range(n) if a.endswith(b[:k]))


def verify(a, b, cap, seconds, *, target=5905):
    """Return SAT/UNSAT/time for a capped fragment tour up to target letters.

    Inputs are labelled Hamiltonian permutation routes on the same alphabet.
    The target defaults to 5905 for the seven-symbol pilot; small controls
    use the same encoding with a shorter explicit target. No archive clauses.
    """
    n = len(a[0])
    edges = set(zip(b, b[1:]))
    f = [[a[0]]]
    for p, q in zip(a, a[1:]):
        if (p, q) not in edges:
            f.append([])
        f[-1].append(q)
    m = len(f)
    budget = target - n - sum(gap(p, q) for z in f for p, q in zip(z, z[1:])) - (m-1)
    if budget < 0:
        return "none"
    cost = {(i, j): gap(x[-1], y[0])-1 for i, x in enumerate(f)
            for j, y in enumerate(f) if i != j and gap(x[-1], y[0]) <= cap}
    for i in range(m):
        cost[m, i] = cost[i, m] = 0
    pool = IDPool()
    arcs = {e: pool.id(("arc", e)) for e in cost}
    cnf = []
    for i in range(m+1):
        for side in (0, 1):
            ls = [v for e, v in arcs.items() if e[side] == i]
            if not ls:
                return "none"
            cnf += CardEnc.equals(lits=ls, bound=1, vpool=pool,
                                  encoding=EncType.seqcounter).clauses
    extra = []
    for e, w in cost.items():
        for j in range(w):
            aux = pool.id(("cost", e, j))
            cnf += [[-arcs[e], aux], [arcs[e], -aux]]
            extra.append(aux)
    if len(extra) > budget:
        cnf += CardEnc.atmost(lits=extra, bound=budget, vpool=pool,
                              encoding=EncType.mtotalizer).clauses
    end = monotonic()+seconds
    with Solver(name="cadical195", bootstrap_with=cnf) as solver:
        while monotonic() < end:
            solver.conf_budget(10_000)
            result = solver.solve_limited()
            if result is None:
                continue
            if not result:
                return "none"
            model = {v for v in solver.get_model() if v > 0}
            succ = {i: j for (i, j), v in arcs.items() if v in model}
            seen = set()
            for i in range(m+1):
                if i in seen:
                    continue
                cycle, j = [], i
                while j not in seen:
                    seen.add(j)
                    k = succ[j]
                    cycle.append((j, k))
                    j = k
                if len(cycle) == m+1:
                    return "sat"
                solver.add_clause([-arcs[e] for e in cycle])
    return "time"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, default=10)
    args = parser.parse_args()
    words = {fingerprint(canonical(w)): canonical(w) for w in
             (ROOT / "data/known/egan_7_5906_all83.txt").read_text().split()}
    for row in map(json.loads, (ROOT / "data/path_relink/egan_common_pilot.jsonl").open()):
        for cap, tag in ((4, "cap4"), (7, "full")):
            if row.get(tag+"_status") != "none":
                continue
            st = verify(route(words[row["a"]]), route(words[row["b"]]), cap, args.seconds)
            print(row["a"], row["b"], cap, st, flush=True)
            if st == "sat":
                raise RuntimeError("independent SAT result disagrees")


if __name__ == "__main__":
    main()
