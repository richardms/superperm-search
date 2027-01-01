"""Exact region re-solve with our own SAT model, a control for `experiments/resolve_sweep.py` (issue 191).

Free the permutations of some 1-cycles, keep the rest of the route (the permutations in the order the string first
shows them) as fixed pieces, and ask whether the freed permutations and the pieces can be joined, in any order, into
a string at least one letter shorter.  Joins use at most `maxw` letters (4, as in `superperm/resolve.py`).

The regions are those of `superperm/resolve.region_around`: grown at random from a seed 1-cycle over 1-cycles that
share a 2-cycle (a 2-cycle is the hop symbol and the cyclic order of the rest).  The model (PySAT, CaDiCaL): one
successor for every node and a dummy node for the two ends of the string; the letters a join takes beyond one are
counted by a cardinality constraint (a modulo totalizer: the plain totalizer took 24 million clauses for a region of
30 1-cycles at six symbols; with `card="kmtotalizer"` the k-simplified modulo totalizer of issue 230, the same
constraint with many fewer clauses on big regions); subtours are cut away as they come up.  Before the SAT call an
assignment bound (Hungarian method, no subtour constraints) often proves the answer "none" at once, and drops every
join whose reduced cost alone does not fit.  An answer "none" is a proof (for joins of at most `maxw` letters).

`sweep` tries one region for every 1-cycle as its seed, takes every shorter string it finds, and repeats until a
whole pass changes nothing.  The region of each seed 1-cycle depends only on that 1-cycle, the size and the
region seed (`seed` of the run; 1 for strings from a file), so an end string whose last pass left no region
undecided has no shorter re-solve for any of these regions.  (A region
that timed out in an earlier pass may have been decided in a later one, so `timeouts`, over all passes, says less.)

    python experiments/region_control/region.py N SEED COUNT SIZE MAXW SECONDS OUT.jsonl
    python experiments/region_control/region.py file STRINGS.txt SIZE MAXW SECONDS OUT.jsonl

The first form takes greedy strings (the generator of the controls of #182 and #189), the second the strings of a
file, one per line.  SEED seeds both the greedy strings and the regions; strings from a file get region seed 1.  One
line per string: `n`, `seed` (null for strings from a file), `index`, `source` (file name, strings from a file only),
`size`, `maxw`, `limit` (seconds per region), `start` and `end` (lengths), `passes`, `gains` (letters gained per
pass), `regions`, `proved` (regions answered "none"), `timeouts` (re-solves that ran out of time, over all passes),
`undecided` (regions that ran out of time in the last pass), `seconds`, `end_string`. Strings whose `index` is
already in OUT are skipped, so a run can be stopped and started again; OUT must hold rows of the same settings only.
"""
from __future__ import annotations

import functools
import itertools
import json
import math
import os
import random
import sys
import time

from pysat.card import CardEnc, EncType
from pysat.formula import IDPool
from pysat.solvers import Solver

# How the budgets of the region models are encoded (issue 230): PySAT's modulo totalizer, as every run before issue
# 230, or the k-simplified one, which counts only up to the bound plus one: the same "at most K", with 9 to 13 times
# fewer clauses on the regions that ran out of memory.  The SAT search differs, so a route found can differ too.
CARDS = ("mtotalizer", "kmtotalizer")


def card_encoding(card: str = "mtotalizer") -> int:
    """PySAT's encoding for a budget: `card` is one of CARDS."""
    if card not in CARDS:
        raise ValueError(f"card must be one of {', '.join(CARDS)}, not {card!r}")
    return getattr(EncType, card)


def weight(p: str, q: str) -> int:
    """Letters appended going from permutation p to permutation q."""
    n = len(p)
    for k in range(1, n):
        if p[k:] == q[:n - k]:
            return k
    return n


@functools.lru_cache(maxsize=None)
def permutation_set(n: int) -> frozenset:
    return frozenset(map("".join, itertools.permutations("123456789"[:n])))


def route_of(s: str, n: int) -> list:
    """The permutations in the order the string first shows them."""
    windows = dict.fromkeys(s[i:i + n] for i in range(len(s) - n + 1))  # in the order of their first showing
    if set(s) <= set("123456789"[:n]):
        perms = permutation_set(n)
        route = [w for w in windows if w in perms]
    else:
        route = [w for w in windows if len(set(w)) == n]
    assert len(route) == math.factorial(n), "not a superpermutation"
    return route


def weights(route: list) -> list:
    """Letters appended at every step of a route (most steps append one)."""
    return [1 if p[1:] == q[:-1] else weight(p, q) for p, q in zip(route, route[1:])]


def length_of(route: list) -> int:
    return len(route[0]) + sum(weights(route))


def string_of(route: list) -> str:
    return route[0] + "".join(q[-k:] for q, k in zip(route[1:], weights(route)))


def one_cycle(p: str) -> str:
    i = p.index("1")
    return p[i:] + p[:i]


def two_cycle(p: str) -> tuple:
    """The 2-cycle of the weight-2 edge leaving p (superperm.analysis.two_cycle_of_jump)."""
    rest = p[1:]
    i = rest.index(min(rest))
    return p[0], rest[i:] + rest[:i]


def neighbours(n: int) -> dict:
    members = {}
    for t in itertools.permutations("123456789"[:n]):
        p = "".join(t)
        members.setdefault(two_cycle(p), set()).add(one_cycle(p))
    nb = {}
    for group in members.values():
        for c in group:
            nb.setdefault(c, set()).update(group - {c})
    return nb


def region_around(seed: str, size: int, nb: dict, rng: random.Random) -> set:
    chosen, seen, frontier = [seed], {seed}, [seed]
    while len(chosen) < size and frontier:
        c = frontier.pop(rng.randrange(len(frontier)))
        nxt = sorted(nb[c] - seen)
        rng.shuffle(nxt)
        for d in nxt:
            if len(chosen) >= size:
                break
            seen.add(d)
            chosen.append(d)
            frontier.append(d)
    return set(chosen)


def assignment(cost: list) -> tuple:
    """Min-cost assignment, Hungarian method with potentials.  cost: square list of lists (use a big number for no
    edge).  -> (value, row potentials, column potentials), cost[i][j] - row[i] - col[j] >= 0 everywhere."""
    m = len(cost)
    big = float("inf")
    u, v, p, way = [0] * (m + 1), [0] * (m + 1), [0] * (m + 1), [0] * (m + 1)
    for i in range(1, m + 1):
        p[0], j0 = i, 0
        minv, used = [big] * (m + 1), [False] * (m + 1)
        while True:
            used[j0] = True
            i0, delta, j1 = p[j0], big, 0
            row, ui0 = cost[i0 - 1], u[i0]
            for j in range(1, m + 1):
                if not used[j]:
                    cur = row[j - 1] - ui0 - v[j]
                    if cur < minv[j]:
                        minv[j], way[j] = cur, j0
                    if minv[j] < delta:
                        delta, j1 = minv[j], j
            for j in range(m + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break
    return -v[0], u[1:], v[1:]


def pieces(route: list, free_cycles: set) -> list:
    """The nodes: each freed permutation, and each most run of kept permutations, in route order."""
    nodes, i = [], 0
    while i < len(route):
        if one_cycle(route[i]) in free_cycles:
            nodes.append([route[i]])
            i += 1
            continue
        j = i
        while j + 1 < len(route) and one_cycle(route[j + 1]) not in free_cycles:
            j += 1
        nodes.append(route[i:j + 1])
        i = j + 1
    return nodes


def resolve(route: list, free_cycles: set, maxw: int = 4, seconds: float = 60.0, target: int | None = None,
            card: str = "mtotalizer"):
    """-> (status, new route or None, number of nodes).  status 'improved': a route of length at most `target`
    (default: one letter shorter); 'none': proved that there is none with joins of at most maxw letters; 'time'.
    `card` encodes the budget (`card_encoding`)."""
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
                return "improved", new, m
            for cyc in cycles:
                inside = set(cyc)
                solver.add_clause([lit for (u, v), lit in x.items() if u in inside and v not in inside])


def sweep(s: str, size: int, maxw: int = 4, seconds: float = 60.0, seed: int = 1):
    """-> (end string, passes, letters gained per pass, regions tried, regions proved, re-solves that ran out of time
    over all passes, regions that ran out of time in the last pass)."""
    n = len(set(s))
    route = route_of(s, n)
    nb = neighbours(n)
    regions = {c: region_around(c, size, nb, random.Random(f"{seed}:{size}:{c}")) for c in sorted(nb)}
    gains, tried, proved, timeouts = [], 0, 0, 0
    while True:
        gained, undecided = 0, 0
        for c in sorted(regions):
            status, new, _ = resolve(route, regions[c], maxw, seconds)
            tried += 1
            if status == "improved":
                gained += length_of(route) - length_of(new)
                route = new
            elif status == "none":
                proved += 1
            else:
                timeouts += 1
                undecided += 1
        gains.append(gained)
        if not gained:
            return string_of(route), len(gains), gains, tried, proved, timeouts, undecided


def greedy(n: int, rng: random.Random) -> str:
    """The greedy strings of the controls of #182 and #189: append the fewest letters that reach a permutation not
    yet in the string, ties broken at random."""
    sym = "123456789"[:n]
    todo = {"".join(p) for p in itertools.permutations(sym)}
    s = "".join(rng.sample(sym, n))
    todo.discard(s)
    while todo:
        for k in range(1, n + 1):
            head = s[len(s) - (n - k):]
            cands = sorted(q for q in todo if q.startswith(head))
            if cands:
                s += rng.choice(cands)[n - k:]
                for i in range(len(s) - n - k + 1, len(s) - n + 1):
                    todo.discard(s[i:i + n])
                break
    return s


def run(n, seed, starts, size, maxw, seconds, out, source=None):
    try:
        with open(out) as fh:
            previous = [json.loads(line) for line in fh if line.strip()]
    except FileNotFoundError:
        previous = []
    settings = dict(n=n, seed=seed, size=size, maxw=maxw, limit=seconds, source=source)
    if any(row.get(k) != v for row in previous for k, v in settings.items()):
        raise ValueError(f"{out} holds rows of other settings; use a new output file")
    done = {row["index"] for row in previous}
    with open(out, "a") as fh:
        for i, s0 in enumerate(starts):
            if i in done:
                continue
            t0 = time.time()
            s, passes, gains, tried, proved, timeouts, undecided = sweep(s0, size, maxw, seconds,
                                                                          seed=1 if seed is None else seed)
            d = dict(n=n, seed=seed, index=i, size=size, maxw=maxw, limit=seconds, start=len(s0), end=len(s),
                     passes=passes, gains=gains, regions=tried, proved=proved, timeouts=timeouts, undecided=undecided,
                     seconds=round(time.time() - t0, 1), end_string=s)
            if source is not None:
                d["source"] = source
            fh.write(json.dumps(d) + "\n")
            fh.flush()
            print(json.dumps({k: v for k, v in d.items() if k != "end_string"}), flush=True)


def main(argv):
    if argv[0] == "file":
        with open(argv[1]) as fh:
            starts = ["".join(line.split()) for line in fh if line.strip()]
        n = len(set(starts[0]))
        for t in starts:
            assert len(route_of(t, n)) == math.factorial(n) and length_of(route_of(t, n)) == len(t)
        run(n, None, starts, int(argv[2]), int(argv[3]), float(argv[4]), argv[5], os.path.basename(argv[1]))
        return
    n, seed, count, size, maxw = map(int, argv[:5])
    rng = random.Random(seed)
    starts = [greedy(n, rng) for _ in range(count)]
    run(n, seed, starts, size, maxw, float(argv[5]), argv[6])


if __name__ == "__main__":
    main(sys.argv[1:])
