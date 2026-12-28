"""Make the symbol that never hops hop (issue 233): a region re-solve with one more clause.

In every published string of 5,905 exactly one symbol never hops (issue 72, docs/never_hop.md): the string never
takes a 2-letter step away from a permutation that starts with it.  `forced` re-solves a region of a string (issue
191, with the Lagrangian bound of issue 206 as `region_novel.novel` uses it) and asks, besides the budget, that a
symbol Z hop at least once: one clause, the OR of the joins whose letters make Z hop.  The letters of a join from p
to q of k letters are p and the last k letters of q; Z hops in them when two neighbouring windows that are
permutations lie two letters apart and the first starts with Z (`hop_in`, the reading of `hops.py`), so a hop
between permutations met inside a longer join counts too.  Outside the region the string is the start's own, so when
Z hops nowhere in the start the clause asks exactly for a hop inside the region, and the answer "none" proves that no
string of at most TARGET letters differs from the start only inside the region (joins of at most 4 letters) and lets
Z hop.

    python experiments/never_hop/forced_hop.py around STRINGS SIZE TARGET SECONDS OUT.jsonl [--every 90] [--seed 1]
        [--worker W] [--workers K] [--card kmtotalizer] [--any]
    python experiments/never_hop/forced_hop.py sweep FILE SIZE TARGET SECONDS OUT.jsonl [--seed 1] [--worker W]
        [--workers K] [--card kmtotalizer] [--any]

`around` takes each string of STRINGS ("published" for the 98 published classes of 5,905, `region_relink.published`,
or a file of strings, numbered as `family_relink.family`) and the regions of `region.sweep` (issue 191) grown from
every EVERY-th 1-cycle, as `lagrange_sweep.py around` does; `sweep` takes the string of FILE (its first word) and the
regions grown from every 1-cycle.  Z is the start's one never-hopping symbol: a start with none, or with more than
one, is refused.  With `--any` (issue 251) Z is all of the start's never-hopping symbols, one or more, and the clause
asks that one of them hop: for the strings of Pantone's build, in which five of the seven symbols never hop.  Each
region gets at most SECONDS of SAT.  `--card kmtotalizer` encodes the budgets with the k-simplified modulo totalizer
(issue 230): the same answers "none", with fewer clauses on big regions.

One line per region: `a` and `a_sha` (around: the string's place and the first 16 hex digits of the sha256 of its
string) or `start` (sweep: the same digits), `z`, `cycle` (the seed 1-cycle), `size`, `target`, `seed`, `every`
(around), `card` (only when not the default); `nodes`, `budget` (letters the joins may take), `bound` (the
Lagrangian bound, or the plain assignment bound when that alone is above the budget), `steps`, `own` (letters the
start's own joins take), `hop_joins` (joins of the region that make Z hop), `joins` (kept for SAT: those whose
reduced cost fits the room the bound leaves), `hop_kept` (of them, those that make Z hop), `by` ("joins",
"assignment", "lagrange", "hops" when no kept join makes Z hop, or "sat": what decided it), `status` ("none", "time"
or "found"), `found` (the string, or null), `hops` (its hop counts, symbol by symbol), `never` (its never-hopping
symbols) and `seconds`.  Workers take the regions at their place modulo WORKERS; regions already in OUT are skipped,
and every line of OUT must hold the same settings and come from the same start.
"""
from __future__ import annotations

import argparse
import itertools
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "region_walk"))

import family_relink as FR  # noqa: E402
import hops as H  # noqa: E402
import lagrange_sweep as LS  # noqa: E402
import region_novel as N  # noqa: E402
import region_relink as RL  # noqa: E402
from pysat.card import CardEnc, EncType  # noqa: E402
from pysat.formula import IDPool  # noqa: E402
from pysat.solvers import Solver  # noqa: E402

R, L = N.R, N.L
CARDS = {"mtotalizer": EncType.mtotalizer, "kmtotalizer": EncType.kmtotalizer}


def hop_in(p: str, q: str, k: int, z: str) -> bool:
    """Do the letters of the join from p to q, k letters, make z hop: two neighbouring windows that are permutations,
    two letters apart, the first starting with z?  With several symbols in z (`--any`), one of them."""
    n = len(p)
    s = p + q[n - k:]
    full = set(p)
    pos = [i for i in range(k + 1) if set(s[i:i + n]) == full]
    return any(b - a == 2 and s[a] in z for a, b in zip(pos, pos[1:]))


def forced(route: list, free_cycles: set, z: str, maxw: int = 4, seconds: float = 60.0, target: int | None = None,
           info: dict | None = None, card: str = "mtotalizer"):
    """-> (status, new route or None, number of nodes).  status 'found': a route of at most `target` letters (default:
    the route's own length) whose string lets z hop at a join of the region; 'none': proved that there is none, with
    joins of at most maxw letters; 'time'.  `info`, a dict, gets the budget, the bounds, the joins and `by`."""
    info = {} if info is None else info
    n = len(route[0])
    t0 = time.time()
    nodes = R.pieces(route, free_cycles)
    m = len(nodes)
    if target is None:
        target = R.length_of(route)
    inner = sum(R.weight(p, q) for nd in nodes for p, q in zip(nd, nd[1:]))
    budget = target - n - inner
    own = len(R.string_of(route)) - n - inner
    info.update(nodes=m, budget=budget, own=own)
    if budget < m - 1:
        info.update(by="joins")
        return "none", None, m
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
    hopping = {e for e, k in w_of.items() if hop_in(nodes[e[0]][-1], nodes[e[1]][0], k, z)}
    for v in range(m):
        w_of[(D, v)] = w_of[(v, D)] = 0
    info.update(hop_joins=len(hopping))
    huge = 10 ** 6
    cost = [[huge] * (m + 1) for _ in range(m + 1)]
    for (u, v), k in w_of.items():
        cost[u][v] = k
    value, ru, rv = R.assignment(cost)
    if value > budget:
        info.update(bound=value, by="assignment")
        return "none", None, m
    room = budget - value
    lb = L.bound(m, w_of, budget, L.exit_sets(nodes, free_cycles), stop=own if own <= budget else None)
    info.update(bound=lb["bound"], steps=lb["steps"])
    if lb["proved"]:
        info.update(by="lagrange")
        return "none", None, m
    keep = {e: r // L.SCALE for e, r in lb["reduced"].items() if r <= lb["room"]}
    pool = IDPool()
    x = {e: pool.id(("x",) + e) for e in w_of if cost[e[0]][e[1]] - ru[e[0]] - rv[e[1]] <= room and e in keep}
    hop_kept = [x[e] for e in sorted(hopping) if e in x]
    info.update(joins=len(x), hop_kept=len(hop_kept))
    if not hop_kept:
        info.update(by="hops")
        return "none", None, m
    info.update(by="sat")
    outs = {u: [] for u in range(m + 1)}
    ins = {u: [] for u in range(m + 1)}
    for (u, v), lit in x.items():
        outs[u].append(lit)
        ins[v].append(lit)
    cls = [hop_kept]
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
        cls += CardEnc.atmost(lits=extra, bound=budget - (m - 1), vpool=pool, encoding=CARDS[card]).clauses
    # a route that fits costs at least the bound plus the reduced costs of its joins (`lagrange.py`)
    units = []
    for e, lit in x.items():
        for j in range(keep[e]):
            u_ = pool.id(("z",) + e + (j,))
            cls += [[-lit, u_], [lit, -u_]]
            units.append(u_)
    if len(units) > lb["room"] // L.SCALE:
        cls += CardEnc.atmost(lits=units, bound=lb["room"] // L.SCALE, vpool=pool, encoding=CARDS[card]).clauses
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
                assert sorted(new) == sorted(route) and R.length_of(new) <= target
                return "found", new, m
            for cyc in cycles:
                inside = set(cyc)
                solver.add_clause([lit for (u, v), lit in x.items() if u in inside and v not in inside])


def one(route: list, free: set, z: str, target: int, seconds: float, card: str = "mtotalizer") -> dict:
    """One region: the fields of its line after the settings."""
    n = len(route[0])
    info = {}
    t0 = time.time()
    status, new, m = forced(route, free, z, 4, seconds, target, info, card)
    row = dict(nodes=m, budget=info["budget"], bound=info.get("bound"), steps=info.get("steps"), own=info["own"],
               hop_joins=info.get("hop_joins"), joins=info.get("joins"), hop_kept=info.get("hop_kept"),
               by=info["by"], status=status, found=None, hops=None, never=None)
    if new is not None:
        s = R.string_of(new)
        hops = H.hop_counts(s, n)
        assert len(s) <= target and any(hops[H.SYMBOLS.index(c)] > 0 for c in z)
        assert len({s[i:i + n] for i in range(len(s) - n + 1) if len(set(s[i:i + n])) == n}) == len(route)
        row.update(found=s, hops=hops, never=H.never_hopping(s, n))
    row["seconds"] = round(time.time() - t0, 2)
    return row


def symbol_of(s: str, n: int, any_never: bool = False) -> str:
    """The one symbol of s that never hops; with `any_never`, all of them (one or more), joined."""
    z = H.never_hopping(s, n)
    if any_never:
        assert z, "the start must have a never-hopping symbol"
        return "".join(z)
    assert len(z) == 1, f"the start must have exactly one never-hopping symbol, not {z}"
    return z[0]


def _line(**fields) -> str:
    """One line of OUT; `card` is left out for the default encoding."""
    return json.dumps({k: v for k, v in fields.items() if not (k == "card" and v == "mtotalizer")}) + "\n"


def _done(out: str, settings: dict, key, same=lambda r: True) -> set:
    """The keys of the regions OUT already holds; every line must hold `settings` and pass `same`."""
    done = set()
    if os.path.exists(out):
        for x in open(out):
            r = json.loads(x)
            assert {k: r.get(k, "mtotalizer" if k == "card" else None) for k in settings} == settings, \
                "OUT holds other settings"
            assert same(r), "OUT holds a region of another start"
            done.add(key(r))
    return done


def sweep(a) -> None:
    s = Path(a.file).read_text().split()[0]
    n = len(set(s))
    route = R.route_of(s, n)
    assert R.string_of(route) == s, "the string must spell its own order of first occurrences"
    z = symbol_of(s, n, a.any)
    nb = R.neighbours(n)
    settings = dict(start=RL.sha(s), z=z, size=a.size, target=a.target, seed=a.seed, card=a.card)
    done = _done(a.out, settings, lambda r: r["cycle"])
    with open(a.out, "a") as fh:
        for i, c in enumerate(sorted(nb)):
            if i % a.workers != a.worker or c in done:
                continue
            row = one(route, LS.region_of(c, a.size, nb, a.seed), z, a.target, a.seconds, a.card)
            fh.write(_line(cycle=c, **settings, **row))
            fh.flush()


def around(a) -> None:
    keys = RL.published() if a.strings == "published" else FR.family(a.strings)
    n = len(set(keys[0]))
    nb = R.neighbours(n)
    chosen = sorted(nb)[::a.every]
    settings = dict(size=a.size, target=a.target, seed=a.seed, every=a.every, card=a.card)
    shas = [RL.sha(k) for k in keys]
    done = _done(a.out, settings, lambda r: (r["a"], r["cycle"]),
                 lambda r: 0 <= r["a"] < len(keys) and r["a_sha"] == shas[r["a"]])
    jobs = [(i, c) for i in range(len(keys)) for c in chosen]
    with open(a.out, "a") as fh:
        for i in range(len(keys)):
            todo = [c for j, (i2, c) in enumerate(jobs) if i2 == i and j % a.workers == a.worker and (i, c) not in done]
            if not todo:
                continue
            route = R.route_of(keys[i], n)
            assert R.string_of(route) == keys[i], "each string must spell its own order of first occurrences"
            z = symbol_of(keys[i], n, a.any)
            for c in todo:
                row = one(route, LS.region_of(c, a.size, nb, a.seed), z, a.target, a.seconds, a.card)
                fh.write(_line(a=i, a_sha=shas[i], z=z, cycle=c, **settings, **row))
                fh.flush()


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="mode", required=True)
    sw = sub.add_parser("sweep")
    sw.add_argument("file")
    ar = sub.add_parser("around")
    ar.add_argument("strings")
    for p in (sw, ar):
        p.add_argument("size", type=int)
        p.add_argument("target", type=int)
        p.add_argument("seconds", type=float)
        p.add_argument("out")
        p.add_argument("--seed", type=int, default=1)
        p.add_argument("--worker", type=int, default=0)
        p.add_argument("--workers", type=int, default=1)
        p.add_argument("--card", choices=sorted(CARDS), default="mtotalizer", help="encoding of the budgets")
        p.add_argument("--any", action="store_true",
                       help="a start may have several never-hopping symbols; one of them must hop (issue 251)")
    ar.add_argument("--every", type=int, default=90)
    a = ap.parse_args(argv)
    dict(sweep=sweep, around=around)[a.mode](a)


if __name__ == "__main__":
    main()
