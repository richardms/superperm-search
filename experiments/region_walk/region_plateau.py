"""The region re-solve of issue 191 with a target length and an option for a different route (issue 194).

`resolve(route, free_cycles, maxw, seconds, target, different)` frees every permutation of the given 1-cycles, keeps
the rest of the route as pieces and asks for a route of at most `target` letters (default: one fewer than now).  With
`different=True` the new route must leave out at least one join of the old one, which lets a walk move between
routes of the same length.  The model is that of `experiments/region_control/region.py`: an assignment bound with a
reduced-cost filter, then CaDiCaL with exactly one successor and predecessor per node, a modulo totalizer for the
letters beyond one per join, and subtours cut away as they come up.  An answer "none" is a proof for joins of at most
`maxw` letters.  A different route can spell the same string as the old one (a permutation met early inside a
join), so walks count the different strings they meet, not their moves.
"""
from __future__ import annotations

import itertools
import sys
import time
from pathlib import Path

from pysat.card import CardEnc, EncType
from pysat.formula import IDPool
from pysat.solvers import Solver

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "region_control"))
from region import assignment, card_encoding, length_of, pieces, weight  # noqa: E402


def resolve(route: list, free_cycles: set, maxw: int = 4, seconds: float = 60.0, target: int | None = None,
            different: bool = False, card: str = "mtotalizer"):
    """-> (status, new route or None, number of nodes).  status 'improved': a route of length at most `target`
    (default: one letter shorter); 'none': proved that there is none with joins of at most maxw letters; 'time'.
    With different=True the new route must differ from the old one (for walks at equal length).  `card` encodes the
    budget (`region.card_encoding`, issue 230)."""
    n = len(route[0])
    t0 = time.time()
    nodes = pieces(route, free_cycles)
    m = len(nodes)
    if target is None:
        target = length_of(route) - 1
    inner = sum(weight(p, q) for nd in nodes for p, q in zip(nd, nd[1:]))
    budget = target - n - inner          # letters the m - 1 joins may take together
    if budget < m - 1:
        return "none", None, m
    D = m                                # the dummy node: the two ends of the string
    by_entry = {}
    for v, nd in enumerate(nodes):
        by_entry.setdefault(nd[0], []).append(v)
    w_of = {}
    for u, nd in enumerate(nodes):
        p = nd[-1]
        for k in range(1, min(maxw, budget - (m - 2)) + 1):
            for tail in itertools.permutations(p[:k]):
                q = p[k:] + "".join(tail)
                if weight(p, q) == k:
                    for v in by_entry.get(q, []):
                        if v != u:
                            w_of[(u, v)] = k
    for v in range(m):
        w_of[(D, v)] = w_of[(v, D)] = 0
    huge = 10 ** 6
    cost = [[huge] * (m + 1) for _ in range(m + 1)]
    for (u, v), k in w_of.items():
        cost[u][v] = k
    value, ru, rv = assignment(cost)
    if value > budget:
        return "none", None, m
    room = budget - value
    pool = IDPool()
    x = {e: pool.id(("x",) + e) for e in w_of if cost[e[0]][e[1]] - ru[e[0]] - rv[e[1]] <= room}
    outs = {u: [] for u in range(m + 1)}
    ins = {u: [] for u in range(m + 1)}
    for (u, v), lit in x.items():
        outs[u].append(lit)
        ins[v].append(lit)
    cls = []
    for u in range(m + 1):
        for lits in (outs[u], ins[u]):
            if not lits:
                return "none", None, m
            cls += CardEnc.equals(lits=lits, bound=1, vpool=pool, encoding=EncType.seqcounter).clauses
    extra = []
    for (u, v), lit in x.items():
        for j in range(w_of[(u, v)] - 1):
            y = pool.id(("y", u, v, j))
            cls += [[-lit, y], [lit, -y]]
            extra.append(y)
    if len(extra) > budget - (m - 1):
        cls += CardEnc.atmost(lits=extra, bound=budget - (m - 1), vpool=pool, encoding=card_encoding(card)).clauses
    if different:
        # the old route joins its nodes in their order along the string; some old join must go.  When a join of the
        # old route is not in the model, the old route cannot come back and no clause is needed: the join is longer
        # than maxw letters (the standard 873 has one of 5), or the bound dropped it because the old route is longer
        # than the target.  At a target of at least the old route's length every join it has fits.
        old = [(D, 0)] + [(u, u + 1) for u in range(m - 1)] + [(m - 1, D)]
        if all(e in x for e in old):
            cls.append([-x[e] for e in old])
        else:
            assert not (all(e in w_of for e in old) and target >= length_of(route)), "an old join was filtered out"
    with Solver(name="cadical195", bootstrap_with=cls) as solver:
        while True:
            if time.time() - t0 > seconds:
                return "time", None, m
            solver.conf_budget(100_000)
            r = solver.solve_limited()
            if r is None:
                continue
            if not r:
                return "none", None, m
            model = {lit for lit in solver.get_model() if lit > 0}
            succ = {u: v for (u, v), lit in x.items() if lit in model}
            seen, cycles = set(), []
            for start in range(m + 1):
                if start not in seen:
                    cyc, u = [], start
                    while u not in seen:
                        seen.add(u)
                        cyc.append(u)
                        u = succ[u]
                    cycles.append(cyc)
            if len(cycles) == 1:
                new, u = [], succ[D]
                while u != D:
                    new += nodes[u]
                    u = succ[u]
                assert sorted(new) == sorted(route) and length_of(new) <= target
                assert not different or new != route
                return "improved", new, m
            for cyc in cycles:
                inside = set(cyc)
                solver.add_clause([lit for (u, v), lit in x.items() if u in inside and v not in inside])


