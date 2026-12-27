"""Exact novelty search (issue 197): is every string within one region re-solve of a string a stored one?

A region re-solve (issue 191) in which every stored string that the region can express is forbidden.  A region can
turn the start string into a string B exactly when every step of the start (two permutations next to each other in
the order of first occurrence) that B does not take has a freed permutation at one end; `near` lists, once per
start, every renaming and direction of every stored string with at most 2 x SIZE x N broken steps, and each region
forbids the routes of those it can express.  A route can also spell a stored string while its own order of first
occurrences is another route (a permutation met early inside a join), so every route the solver finds is checked by
its string: a stored one counts as `again` and is forbidden in turn; any other is a new string, listed and forbidden
in turn.  So each region is enumerated, and its answer "none" proves that every string of at most the start's length
within the region's reach (joins of at most MAXW letters) is stored or listed.

    python experiments/region_walk/region_novel.py --n N --start FILE --index I --stored FILE [FILE ...]
        --size K --seconds S --out OUT.jsonl [--seed 1] [--hide CANON ...] [--cycles C ...] [--region C ...]
        [--most 20] [--maxw 4]

The regions are those of `region.sweep` (one per seed 1-cycle, grown with region seed SEED), or one given region.
`--hide` leaves stored strings out of the clauses, for controls.  One line per region: the seed `cycle`, `region`,
`nodes`, `forbidden` (stored labelled strings the region can express), `again`, `status` ("none", "time" or "most"),
`found` (new strings: length, canonical form, whether hidden, the string), `seconds`.  Regions already in OUT are
skipped, so a run can be stopped and started again.
"""
from __future__ import annotations

import argparse
import itertools
import json
import random
import sys
import time
from pathlib import Path

import numpy as np
from pysat.card import CardEnc, EncType
from pysat.formula import IDPool
from pysat.solvers import Solver

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "region_control"))
import region as R  # noqa: E402

SYM = '123456789'


def canon(t: str) -> str:
    out = []
    for u in (t, t[::-1]):
        m = {}
        out.append(''.join(m.setdefault(c, str(len(m) + 1)) for c in u))
    return min(out)


def words(paths: list, length: int, n: int) -> list:
    """Every whitespace-separated word of exactly `length` letters over the first n symbols, one per class."""
    seen, out = set(), []
    for path in paths:
        for line in open(path):
            for w in line.split():
                if len(w) == length and set(w) <= set(SYM[:n]):
                    k = canon(w)
                    if k not in seen:
                        seen.add(k)
                        out.append(w)
    return out


class Perms:
    def __init__(self, n: int):
        self.n = n
        self.list = [''.join(p) for p in itertools.permutations(SYM[:n])]
        self.index = {p: i for i, p in enumerate(self.list)}
        self.letters = np.array([[int(c) - 1 for c in p] for p in self.list], dtype=np.int64)
        self.powers = n ** np.arange(n)
        codes = (self.letters * self.powers).sum(1)
        self.order = np.argsort(codes)
        self.sorted_codes = codes[self.order]

    def apply(self, pi) -> np.ndarray:
        """perm index i -> index of perm i with every letter c replaced by pi[c] (letters 0..n-1)."""
        codes = (np.asarray(pi)[self.letters] * self.powers).sum(1)
        return self.order[np.searchsorted(self.sorted_codes, codes)]


def near(route: list, stored: list, P: Perms, limit: int) -> list:
    """Every renaming and direction of each stored string that breaks at most `limit` steps of `route` (a step is
    two permutations next to each other in the order of first occurrence) -> [(indices of the broken steps,
    labelled string)], one entry per different labelled string."""
    n = P.n
    r = np.array([P.index[p] for p in route])
    a, b = r[:-1], r[1:]
    texts, succ = [], []  # int32 successors: 22,560 classes of 872 in both directions take 130 MB
    for s in stored:
        for u in (s, s[::-1]):
            idx = [P.index[p] for p in R.route_of(u, n)]
            sa = np.full(len(P.list), -1, dtype=np.int32)
            sa[idx[:-1]] = idx[1:]
            texts.append(u)
            succ.append(sa)
    SUCC = np.stack(succ)
    out, seen = [], set()
    for pi in itertools.permutations(range(n)):
        # perm x -> pi^-1(x): S = pi(T) takes the step x -> y exactly when T takes pi^-1 x -> pi^-1 y
        A = P.apply(np.argsort(pi))
        match = SUCC[:, A[a]] == A[b][None, :]
        broken = (~match).sum(1)
        for j in np.nonzero(broken <= limit)[0]:
            lab = ''.join(SYM[pi[int(c) - 1]] for c in texts[j])
            if lab not in seen:
                seen.add(lab)
                out.append((np.nonzero(~match[j])[0], lab))
    return out


def node_sequence(s: str, nodes: list, n: int) -> list | None:
    """The nodes of a region model in the order the string s meets them, or None if s does not keep every piece."""
    first = {nd[0]: v for v, nd in enumerate(nodes)}
    ro = R.route_of(s, n)
    seq, i = [], 0
    while i < len(ro):
        v = first.get(ro[i])
        if v is None or ro[i:i + len(nodes[v])] != nodes[v]:
            return None
        seq.append(v)
        i += len(nodes[v])
    return seq


def novel(route: list, free_cycles: set, forbid: list, known: set, maxw: int = 4, seconds: float = 60.0,
          target: int | None = None, most: int = 20):
    """-> (status, [new routes], number of nodes, number of forbidden strings that the region can express, number of
    other routes met that spell a known string).
    status 'none': every route of length at most target (default: the route's own length) within the region's reach,
    joins of at most maxw letters, spells a known string (canonical form in `known`) or is listed; 'time'; 'most':
    stopped after `most` new routes.  `forbid` holds labelled strings whose routes are forbidden from the start (only
    those that keep every piece of the region matter).  A route can spell a string whose own order of first
    occurrences is another route (a permutation met early inside a join), so every route found is also checked by
    its string, and forbidden in turn."""
    n = len(route[0])
    t0 = time.time()
    nodes = R.pieces(route, free_cycles)
    m = len(nodes)
    if target is None:
        target = R.length_of(route)
    inner = sum(R.weight(p, q) for nd in nodes for p, q in zip(nd, nd[1:]))
    budget = target - n - inner
    if budget < m - 1:
        return "none", [], m, 0, 0
    D = m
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
        w_of[(D, v)] = w_of[(v, D)] = 0
    huge = 10 ** 6
    cost = [[huge] * (m + 1) for _ in range(m + 1)]
    for (u, v), k in w_of.items():
        cost[u][v] = k
    value, ru, rv = R.assignment(cost)
    if value > budget:
        return "none", [], m, 0, 0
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
                return "none", [], m, 0, 0
            cls += CardEnc.equals(lits=lits, bound=1, vpool=pool, encoding=EncType.seqcounter).clauses
    extra = []
    for (u, v), lit in x.items():
        for j in range(w_of[(u, v)] - 1):
            y = pool.id(("y", u, v, j))
            cls += [[-lit, y], [lit, -y]]
            extra.append(y)
    if len(extra) > budget - (m - 1):
        cls += CardEnc.atmost(lits=extra, bound=budget - (m - 1), vpool=pool, encoding=EncType.mtotalizer).clauses

    def block(seq):
        arcs = [(D, seq[0])] + list(zip(seq, seq[1:])) + [(seq[-1], D)]
        if all(e in x for e in arcs):
            return [-x[e] for e in arcs]
        # an arc the model lacks: longer than maxw, or dropped by the bound, so the route cannot come back
        return None

    expressible = 0
    for s in forbid:
        seq = node_sequence(s, nodes, n)
        if seq is not None:
            expressible += 1
            c = block(seq)
            if c is not None:
                cls.append(c)
    found, again = [], 0
    with Solver(name="cadical195", bootstrap_with=cls) as solver:
        while True:
            if time.time() - t0 > seconds:
                return "time", found, m, expressible, again
            solver.conf_budget(100_000)
            r = solver.solve_limited()
            if r is None:
                continue
            if not r:
                return "none", found, m, expressible, again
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
                seq, u = [], succ[D]
                while u != D:
                    seq.append(u)
                    u = succ[u]
                new = [p for v in seq for p in nodes[v]]
                assert sorted(new) == sorted(route) and R.length_of(new) <= target
                if canon(R.string_of(new)) in known:
                    again += 1
                else:
                    found.append(new)
                    if len(found) >= most:
                        return "most", found, m, expressible, again
                solver.add_clause(block(seq))
                continue
            for cyc in cycles:
                inside = set(cyc)
                solver.add_clause([lit for (u, v), lit in x.items() if u in inside and v not in inside])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--n', type=int, required=True)
    ap.add_argument('--start', required=True)
    ap.add_argument('--index', type=int, default=0)
    ap.add_argument('--stored', nargs='+', required=True)
    ap.add_argument('--size', type=int, required=True)
    ap.add_argument('--seconds', type=float, default=60.0)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--hide', nargs='*', default=[], help='canonical forms of stored strings to leave out')
    ap.add_argument('--cycles', nargs='*', default=None, help='seed 1-cycles (default: all)')
    ap.add_argument('--region', nargs='*', default=None, help='one region given by its 1-cycles (for controls)')
    ap.add_argument('--most', type=int, default=20)
    ap.add_argument('--maxw', type=int, default=4)
    ap.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    n = a.n
    s = [x.strip() for x in open(a.start) if x.strip()][a.index]
    L = len(s)
    route = R.route_of(s, n)
    assert R.string_of(route) == s or len(R.string_of(route)) <= L
    stored = words(a.stored, L, n)
    hide = set(a.hide)
    stored_keys = {canon(w) for w in stored}
    assert hide <= stored_keys, hide - stored_keys
    kept = [w for w in stored if canon(w) not in hide]
    P = Perms(n)
    limit = 2 * a.size * n
    t0 = time.time()
    cand = near(route, kept, P, limit)
    print(json.dumps(dict(stored=len(stored), hidden=len(hide), candidates=len(cand), limit=limit,
                          seconds=round(time.time() - t0, 1))), flush=True)
    nb = R.neighbours(n)
    seeds = sorted(nb) if a.cycles is None else a.cycles
    if a.region is not None:
        assert set(a.region) <= set(nb) and len(a.region) <= a.size
        seeds = ['given']
    done = set()
    try:
        done = {json.loads(x)['cycle'] for x in open(a.out)}
    except FileNotFoundError:
        pass
    r = np.array([P.index[p] for p in route])
    ra, rb = r[:-1], r[1:]
    with open(a.out, 'a') as fh:
        for c in seeds:
            if c in done:
                continue
            if a.region is not None:
                free = set(a.region)
            else:
                free = R.region_around(c, a.size, nb, random.Random(f"{a.seed}:{a.size}:{c}"))
            mask = np.zeros(len(P.list), dtype=bool)
            for i, p in enumerate(P.list):
                if R.one_cycle(p) in free:
                    mask[i] = True
            forbid = [lab for idx, lab in cand if np.all(mask[ra[idx]] | mask[rb[idx]])]
            t1 = time.time()
            status, found, m, expressible, again = novel(route, free, forbid, stored_keys - hide, a.maxw, a.seconds,
                                                         most=a.most)
            strings = [R.string_of(f) for f in found]
            for t in strings:
                assert canon(t) not in (stored_keys - hide), 'a stored string came back'
            row = dict(n=n, index=a.index, seed=a.seed, size=a.size, cycle=c, region=sorted(free), nodes=m,
                       forbidden=len(forbid), expressible=expressible, again=again, status=status,
                       found=[dict(length=len(t), key=canon(t), hidden=canon(t) in hide, string=t) for t in strings],
                       seconds=round(time.time() - t1, 2))
            fh.write(json.dumps(row) + '\n')
            fh.flush()


if __name__ == '__main__':
    main()
