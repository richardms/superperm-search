"""Exact novelty search (issue 197): is every string within one region re-solve of a string a stored one?

A region re-solve (issue 191) in which every stored string that the region can express is forbidden.  A region can
turn the start's route into the route of a string B (its order of first occurrences) exactly when every step of the
start (two permutations next to each other in that order) that B's route does not take has a freed permutation at one
end; `near` lists, once per start, every renaming and direction of every stored string with at most 2 x SIZE x N
broken steps, and each region forbids the routes of those it can express (when the route spells exactly that
string).  The cover test is about routes: a route can also spell a string whose own order of first occurrences is
another route (a permutation met early inside a join), so a region can reach a string by a route the test does not
see.  That is why every route the solver finds is checked by its string: a stored one counts as `again` and is
forbidden in turn; any other is a new string, listed and forbidden in turn.  So each region is enumerated, and its
answer "none" proves that every string of at most the start's length within the region's reach (joins of at most
MAXW letters) is stored or listed.  Stored strings of every length up to the start's are read.

    python experiments/region_walk/region_novel.py --n N --start FILE --index I --stored FILE [FILE ...]
        --size K --seconds S --out OUT.jsonl [--seed 1] [--hide CANON ...] [--cycles C ...] [--region C ...]
        [--most 20] [--maxw 4]

The regions are those of `region.sweep` (one per seed 1-cycle, grown with region seed SEED), or one given region.
`--hide` leaves stored strings out of the clauses, for controls.  One line per region: the seed `cycle`, `region`,
`nodes`, `forbidden` (stored labelled strings the region can express), `again`, `status` ("none", "time" or "most"),
`found` (new strings: length, canonical form, whether hidden, the string), `seconds`; each line also carries the
settings (start, stored and hidden classes by sha256, seed, size, join limit, time limit).  Regions already in OUT are
skipped, so a run can be stopped and started again; OUT must hold rows of the same settings.
"""
from __future__ import annotations

import argparse
import functools
import hashlib
import itertools
import json
import math
import random
import sys
import time
from pathlib import Path

import numpy as np
from pysat.card import CardEnc, EncType
from pysat.formula import IDPool
from pysat.solvers import Solver

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "region_control"))
import lagrange as L  # noqa: E402
import region as R  # noqa: E402

SYM = '123456789'


def canon(t: str) -> str:
    """The string up to renaming the symbols and reading backwards: rename by first appearance, take the smaller."""
    out = []
    for u in (t, t[::-1]):
        first = sorted(set(u), key=u.index)
        out.append(u.translate({ord(c): str(i) for i, c in enumerate(first, 1)}))
    return min(out)


@functools.lru_cache(maxsize=None)
def window_numbers(n: int) -> np.ndarray:
    """For n up to 7: the number of a window from its code (three bits a symbol), n! where it is no permutation."""
    table = np.full(8 ** n, math.factorial(n), dtype=np.int16)
    for i, p in enumerate(itertools.permutations(range(1, n + 1))):
        table[sum(c << 3 * (n - 1 - j) for j, c in enumerate(p))] = i
    return table


def is_superpermutation(w: str, n: int) -> bool:
    if n <= 7 and len(w) >= n and set(w) <= set(SYM[:n]):
        a = np.frombuffer(w.encode(), dtype=np.uint8).astype(np.int32) - 48
        m = len(a) - n + 1
        code = a[:m].copy()
        for i in range(1, n):
            code <<= 3
            code |= a[i:i + m]
        seen = np.zeros(math.factorial(n) + 1, dtype=bool)
        seen[window_numbers(n)[code]] = True
        return bool(seen[:-1].all())
    return len({w[i:i + n] for i in range(len(w) - n + 1) if len(set(w[i:i + n])) == n}) == math.factorial(n)


def words(paths: list, length: int, n: int, shorter: bool = False) -> list:
    """Every whitespace-separated word of exactly `length` letters over the first n symbols, one per class; with
    shorter=True also every shorter one that is a superpermutation (a search for strings of at most `length` letters
    must know the stored strings that are shorter too)."""
    seen, out = set(), []
    for path in paths:
        for line in open(path):
            for w in line.split():
                if not set(w) <= set(SYM[:n]):
                    continue
                if len(w) == length or (shorter and len(w) < length and is_superpermutation(w, n)):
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


def by_step(succ: list) -> np.ndarray:
    """The successor lists as one table, a row a string, kept so that reading the columns of some steps is fast."""
    SUCC = np.asfortranarray(np.stack(succ))
    return SUCC.astype(np.int16, order="F") if SUCC.shape[1] < 1 << 15 else SUCC


def broken_steps(SUCC: np.ndarray, frm: np.ndarray, to: np.ndarray, limit: int) -> tuple:
    """-> (rows of SUCC that break at most `limit` of the steps frm -> to, which steps each of these breaks).  Most rows
    break far more: part of the steps, spread over all of them, already shows that, and only the others are read whole."""
    to = to.astype(SUCC.dtype)
    part = slice(None, None, max(1, len(frm) // (7 * limit + 64)))
    rows = np.flatnonzero((SUCC[:, frm[part]] != to[part]).sum(1) <= limit)
    bad = SUCC[np.ix_(rows, frm)] != to
    keep = bad.sum(1) <= limit
    return rows[keep], bad[keep]


def near(route: list, stored: list, P: Perms, limit: int) -> list:
    """Every renaming and direction of each stored string that breaks at most `limit` steps of `route` (a step is
    two permutations next to each other in the order of first occurrence) -> [(indices of the broken steps,
    labelled string)], one entry per different labelled string."""
    n = P.n
    if not stored:
        return []
    r = np.array([P.index[p] for p in route])
    a, b = r[:-1], r[1:]
    texts, succ = [], []  # 22,560 classes of 872 in both directions take 130 MB as int32
    for s in stored:
        for u in (s, s[::-1]):
            idx = [P.index[p] for p in R.route_of(u, n)]
            sa = np.full(len(P.list), -1, dtype=np.int32)
            sa[idx[:-1]] = idx[1:]
            texts.append(u)
            succ.append(sa)
    SUCC = by_step(succ)
    out, seen = [], set()
    for pi in itertools.permutations(range(n)):
        # perm x -> pi^-1(x): S = pi(T) takes the step x -> y exactly when T takes pi^-1 x -> pi^-1 y
        A = P.apply(np.argsort(pi))
        for j, bad in zip(*broken_steps(SUCC, A[a], A[b], limit)):
            lab = ''.join(SYM[pi[int(c) - 1]] for c in texts[j])
            if lab not in seen:
                seen.add(lab)
                out.append((np.nonzero(bad)[0], lab))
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
          target: int | None = None, most: int = 20, lagrange: bool = False, info: dict | None = None,
          card: str = "mtotalizer"):
    """-> (status, [new routes], number of nodes, number of forbidden strings that the region can express, number of
    other routes met that spell a known string).
    status 'none': every route of length at most target (default: the route's own length) within the region's reach,
    joins of at most maxw letters, spells a known string (canonical form in `known`) or is listed; 'time'; 'most':
    stopped after `most` new routes.  `forbid` holds labelled strings whose routes are forbidden from the start (only
    those that keep every piece of the region matter).  A route can spell a string whose own order of first
    occurrences is another route (a permutation met early inside a join), so every route found is also checked by
    its string, and forbidden in turn.
    `lagrange` (issue 206): first the Lagrangian bound of `lagrange.py`; above the budget it answers "none" at once,
    otherwise it drops every join whose reduced cost does not fit and limits the reduced costs of the joins taken to
    the room.  `info`, a dict, gets the budget, the bound, the joins kept and `by`: what decided the region
    ("joins": too few letters for the joins, "assignment", "lagrange", or "sat" when the SAT model ran).  `card`
    encodes the budgets (`region.card_encoding`, issue 230)."""
    n = len(route[0])
    t0 = time.time()
    nodes = R.pieces(route, free_cycles)
    m = len(nodes)
    if target is None:
        target = R.length_of(route)
    inner = sum(R.weight(p, q) for nd in nodes for p, q in zip(nd, nd[1:]))
    budget = target - n - inner
    if budget < m - 1:
        if info is not None:
            info.update(budget=budget, proved=True, by="joins")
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
        if info is not None:
            info.update(budget=budget, bound=value, proved=True, by="assignment")
        return "none", [], m, 0, 0
    room = budget - value
    keep = None
    if lagrange:
        # the route itself costs `own` letters of joins; when it fits, no bound can pass that
        own = len(R.string_of(route)) - n - inner
        lb = L.bound(m, w_of, budget, L.exit_sets(nodes, free_cycles), stop=own if own <= budget else None)
        if info is not None:
            info.update(bound=lb["bound"], budget=budget, proved=lb["proved"], sets=lb["sets"], steps=lb["steps"],
                        by="lagrange" if lb["proved"] else "sat")
        if lb["proved"]:
            return "none", [], m, 0, 0
        keep = {e: r // L.SCALE for e, r in lb["reduced"].items() if r <= lb["room"]}
    pool = IDPool()
    x = {e: pool.id(("x",) + e) for e in w_of if cost[e[0]][e[1]] - ru[e[0]] - rv[e[1]] <= room
         and (keep is None or e in keep)}
    if info is not None:
        info.update(joins=len(x))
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
        cls += CardEnc.atmost(lits=extra, bound=budget - (m - 1), vpool=pool, encoding=R.card_encoding(card)).clauses
    if keep is not None:
        # a route that fits costs at least the bound plus the reduced costs of its joins (`lagrange.py`)
        units = []
        for e, lit in x.items():
            for j in range(keep[e]):
                z = pool.id(("z",) + e + (j,))
                cls += [[-lit, z], [lit, -z]]
                units.append(z)
        if len(units) > lb["room"] // L.SCALE:
            cls += CardEnc.atmost(lits=units, bound=lb["room"] // L.SCALE, vpool=pool,
                                  encoding=R.card_encoding(card)).clauses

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
            if R.string_of(R.route_of(s, n)) != s:
                # its order of first occurrences spells another (shorter) string, which may not be known: leave the
                # route to the check by string
                continue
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
    stored = words(a.stored, L, n, shorter=True)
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
    # every row carries the settings, and a run resumes only into a file of the same settings
    settings = dict(n=n, index=a.index, seed=a.seed, size=a.size, maxw=a.maxw, limit=a.seconds,
                    start=hashlib.sha256(s.encode()).hexdigest()[:16],
                    hidden=sorted(hashlib.sha256(k.encode()).hexdigest()[:16] for k in hide),
                    stored=hashlib.sha256("\n".join(sorted(stored_keys)).encode()).hexdigest()[:16])
    done = set()
    try:
        for x in open(a.out):
            old = json.loads(x)
            clash = {k: (old[k], v) for k, v in settings.items() if k in old and old[k] != v}
            if a.region is not None and old['region'] != sorted(a.region):
                clash['region'] = 'another region'
            if clash:
                raise SystemExit(f'{a.out} holds regions of other settings: {clash}')
            done.add(old['cycle'])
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
            row = dict(**settings, cycle=c, region=sorted(free), nodes=m,
                       forbidden=len(forbid), expressible=expressible, again=again, status=status,
                       found=[dict(length=len(t), key=canon(t), hidden=canon(t) in hide, string=t) for t in strings],
                       seconds=round(time.time() - t1, 2))
            fh.write(json.dumps(row) + '\n')
            fh.flush()


if __name__ == '__main__':
    main()
