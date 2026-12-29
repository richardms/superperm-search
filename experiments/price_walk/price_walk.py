"""Walks by exact region re-solves with a changed price for heavy joins (issue 140, 27 December 2026).

A join of k letters costs D*k + MU*max(0, k - 2) instead of k.  With MU > 0 a re-solve that trades a row of the main
path for a loop pays even when the string grows, so a walk from a published 5,905 moves towards fewer rows (towards
Egan's end of the scale of issue 50); with MU < 0 it moves towards more rows.  With D 1, MU 0 and a cap the walk is a
descent at the true length that keeps Y, the letters of joins beyond two over the whole string, at most the cap.  That
favours fewer heavy joins but does not cap the rows: a join of four letters can give way to two of three with the
same Y and one row more (the rows stay at most Y + 1).

    python experiments/price_walk/price_walk.py START D MU SIZE SECONDS STEPS SEED OUT.jsonl [--cap Y|start]
        [--loops [LO:]HI] [--card kmtotalizer] [--sideways]

START is `published:I` (the I-th of `region_relink.published()`), `FILE:I` (the I-th string of FILE in
`family_relink.family` order), `WALK.jsonl:I` (the I-th string a walk took, -1 for its last) or `RUN:I` (the same
for a run of `data/price_walk/price_walk_runs.jsonl.gz` or `data/price_walk_harvest/harvest_runs.jsonl.gz`, by its
field `run`).  D must be at least 1 and D + MU at least 0, so that every join costs at least D and a longer join no
less (the model's bounds rely on it).  Each step grows a region of SIZE 1-cycles (`lagrange_sweep.region_of`, from a
1-cycle and a region seed drawn from random.Random(SEED)) and asks for a route of the region whose changed cost is
at least one below the string's, with joins of at most 4 letters: the model of `region.resolve` (issue 191) with the
Lagrangian bound of issue 206 on the changed costs (`lagrange.bound`), SAT (CaDiCaL) with the joins whose reduced
cost fits, and at most SECONDS (checked between SAT calls).  A route found is taken: the walk goes on from the
string it spells, from that string's own order of first occurrences (which can only be shorter); a route whose
settled form has lost the lower changed cost, or breaks the cap, is barred inside the search and SAT asked again.

OUT gets a first line with the settings and the start's counts, then one line a step: `step`, `cycle`, `region_seed`,
`status` ("found", "none" or "time"), `seconds`, `nodes`, `by` (what decided it: "joins", "assignment", "lagrange",
"degree", "cap", "loops" or "sat"), `bound`, `budget`, `joins` (kept for SAT); a step taken adds the string's counts and
`string`.  The counts, from the route as in issue 50: `L` (letters), `X` (visits to 1-cycles minus 720: the loops),
`Y`, `w3`, `w4`, `more` (joins of three, four, more letters), `cost` (the changed cost).  Rows = 1 + w3 + w4 + more,
and the main path holds 720 - 5 X of the 1-cycles.

`--card kmtotalizer` (issue 230) encodes the budgets with the k-simplified modulo totalizer (`region.card_encoding`)
instead of the modulo totalizer of every walk before: the same constraints, so the same answers "none", with many
fewer clauses on big regions (9 times fewer on the region of a walk with D 4 that ran out of memory).  The SAT search
differs, so a step can end otherwise in time and a route found can differ.  The first line then holds `card`.

`--loops HI` or `--loops LO:HI` (issue 257) keeps X, the loops of the whole string, at most HI and at least LO (each a
number, or `start` for the start's own), so that the main path keeps between 720 - 5 HI and 720 - 5 LO of the
1-cycles: with D 1, MU 0 a descent at the true length that stays inside a band of M.  Steps that it bars are told by
`by` "loops"; the first line then holds `loops` (HI) and, with LO, `fewest_loops`.

`--sideways` (issue 247): after a step that proves "none", the same region is asked for another string of at most
the same changed cost (`resolve(..., sideways=True)`): it must leave out one of the route's joins between the region's
pieces and spell a string the walk has not met (its start and every string it took).  Such a step is taken with
`status` "side"; every step that asked adds `side` (that answer: "found", "none" or "time"), `side_seconds`, `side_by`
and `side_joins`.  The first line then holds `sideways`.  A walk without the option is the same as before; one with it
draws the same regions from SEED, so it takes the same steps up to its first sideways one.
"""
from __future__ import annotations

import argparse
import gzip
import itertools
import json
import math
import random
import sys
import time
from pathlib import Path

from pysat.card import CardEnc, EncType
from pysat.formula import IDPool
from pysat.solvers import Solver

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments" / "region_walk"))
sys.path.insert(0, str(ROOT / "experiments" / "region_control"))
import family_relink as FR  # noqa: E402
import lagrange as L  # noqa: E402
import lagrange_sweep as LS  # noqa: E402
import region as R  # noqa: E402
import region_relink as RL  # noqa: E402

RUNS = (ROOT / "data" / "price_walk" / "price_walk_runs.jsonl.gz",  # issue 140
        ROOT / "data" / "price_walk_harvest" / "harvest_runs.jsonl.gz")  # issue 226


def price(k: int, d: int, mu: int) -> int:
    """The changed cost of a join of k letters."""
    return d * k + mu * max(0, k - 2)


def cost_of(route: list, d: int, mu: int) -> int:
    return d * len(route[0]) + sum(price(R.weight(p, q), d, mu) for p, q in zip(route, route[1:]))


def counts(route: list) -> dict:
    """Letters, loops X, letters of joins beyond two Y and joins by length, from the route (issue 50's convention:
    X is the visits to 1-cycles beyond one each, 720 of them at seven symbols)."""
    w = [R.weight(p, q) for p, q in zip(route, route[1:])]
    cycles = math.factorial(len(route[0]) - 1)
    return dict(L=len(route[0]) + sum(w), X=1 + sum(1 for k in w if k >= 2) - cycles,
                Y=sum(max(0, k - 2) for k in w), w3=w.count(3), w4=w.count(4), more=sum(1 for k in w if k > 4))


def check_price(d: int, mu: int) -> None:
    """The model needs every join to cost at least D (the price of one letter) and longer joins to cost no less:
    D >= 1 and D + MU >= 0."""
    if d < 1 or d + mu < 0:
        raise ValueError(f"D {d}, MU {mu}: the price of a join must be at least D and grow with its letters "
                         "(D >= 1, D + MU >= 0)")


def resolve(route: list, free: set, d: int, mu: int, seconds: float, maxw: int = 4, cap: int | None = None,
            card: str = "mtotalizer", sideways: bool = False, barred: frozenset = frozenset(), slack: int = 0,
            loops: int | None = None, fewest: int | None = None):
    """-> (status, new route or None, info): a route of the region whose changed cost is at least one below the
    route's ("found"), a proof that there is none ("none"), or "time".  With `cap`, only routes whose Y is at most
    cap; with `loops` and `fewest`, only routes whose X is at most loops and at least fewest (issue 257).  A route
    found is returned settled
    (`settle`: the order of first occurrences of the string it spells), and only if the settled route still has the
    lower changed cost and keeps the caps; a tour whose settled route does not is barred and the search goes on.
    `card` encodes the budgets (`region.card_encoding`).

    With `sideways` the route may cost as much as the route's own plus `slack` (issue 247): it must leave out at least
    one join between the region's pieces that the route has (`region_plateau`'s `different`, issue 194), and the
    string it spells must differ from the route's.  In both modes a settled route whose string is in `barred` is not
    taken: its tour is barred and the search goes on.  "none" then proves that the region holds no other string of
    at most that changed cost outside `barred` (joins of at most `maxw` letters, the cap kept)."""
    check_price(d, mu)
    enc = R.card_encoding(card)
    n = len(route[0])
    t0 = time.time()
    nodes = R.pieces(route, free)
    m = len(nodes)
    if slack and not sideways:
        raise ValueError("a slack needs sideways=True")
    target = cost_of(route, d, mu) + (slack if sideways else -1)
    inner = sum(price(R.weight(p, q), d, mu) for nd in nodes for p, q in zip(nd, nd[1:]))
    budget = target - d * n - inner          # the changed cost the m - 1 joins may take together
    info = dict(nodes=m, budget=budget)
    if budget < d * (m - 1):
        return "none", None, dict(info, by="joins")
    D = m                                    # the dummy node: the two ends of the string
    by_entry = {}
    for v, nd in enumerate(nodes):
        by_entry.setdefault(nd[0], []).append(v)
    w_of, letters = {}, {}
    for u, nd in enumerate(nodes):
        p = nd[-1]
        for k in range(1, maxw + 1):
            if price(k, d, mu) > budget - d * (m - 2):
                break
            for tail in itertools.permutations(p[:k]):
                q = p[k:] + "".join(tail)
                if R.weight(p, q) == k:
                    for v in by_entry.get(q, []):
                        if v != u:
                            w_of[(u, v)] = price(k, d, mu)
                            letters[(u, v)] = k
    for v in range(m):
        w_of[(D, v)] = w_of[(v, D)] = 0
    huge = 10 ** 6
    cost = [[huge] * (m + 1) for _ in range(m + 1)]
    for (u, v), k in w_of.items():
        cost[u][v] = k
    value, ru, rv = R.assignment(cost)
    if value > budget:
        return "none", None, dict(info, by="assignment", bound=value)
    room = budget - value
    lb = L.bound(m, w_of, budget, L.exit_sets(nodes, free))
    info.update(bound=lb["bound"])
    if lb["proved"]:
        return "none", None, dict(info, by="lagrange")
    keep = {e: r // L.SCALE for e, r in lb["reduced"].items() if r <= lb["room"]}
    pool = IDPool()
    x = {e: pool.id(("x",) + e) for e in w_of if cost[e[0]][e[1]] - ru[e[0]] - rv[e[1]] <= room and e in keep}
    info.update(joins=len(x))
    outs = {u: [] for u in range(m + 1)}
    ins = {u: [] for u in range(m + 1)}
    for (u, v), lit in x.items():
        outs[u].append(lit)
        ins[v].append(lit)
    cls = []
    if sideways:
        own = [(D, 0)] + [(u, u + 1) for u in range(m - 1)] + [(m - 1, D)]
        if all(e in x for e in own):  # else every route the model holds leaves one out already
            cls.append([-x[e] for e in own])
        old = R.string_of(route)
    for u in range(m + 1):
        for lits in (outs[u], ins[u]):
            if not lits:
                return "none", None, dict(info, by="degree")
            cls += CardEnc.equals(lits=lits, bound=1, vpool=pool, encoding=EncType.seqcounter).clauses

    def atmost(lits, k):
        if len(lits) > k:
            cls.extend(CardEnc.atmost(lits=lits, bound=k, vpool=pool, encoding=enc).clauses)

    def units(name, per):
        out = []
        for e, lit in x.items():
            for j in range(per(e)):
                y = pool.id((name,) + e + (j,))
                cls.extend([[-lit, y], [lit, -y]])
                out.append(y)
        return out

    # the changed cost of the joins beyond the least (d a join), as in region.resolve
    atmost(units("y", lambda e: max(0, w_of[e] - d) if D not in e else 0), budget - d * (m - 1))
    # a route that fits costs at least the bound plus the reduced costs of its joins (lagrange.py)
    atmost(units("z", lambda e: keep[e]), lb["room"] // L.SCALE)
    if cap is not None:
        yin = sum(max(0, R.weight(p, q) - 2) for nd in nodes for p, q in zip(nd, nd[1:]))
        if cap < yin:
            return "none", None, dict(info, by="cap")
        atmost(units("h", lambda e: max(0, letters[e] - 2) if D not in e else 0), cap - yin)
    if loops is not None or fewest is not None:
        # X = 1 + (joins of two letters or more) - (n-1)!: so many such joins between the region's pieces
        hin = sum(1 for nd in nodes for p, q in zip(nd, nd[1:]) if R.weight(p, q) >= 2)
        heavy = [lit for e, lit in x.items() if D not in e and letters[e] >= 2]
        if loops is not None:
            most = loops + math.factorial(n - 1) - 1 - hin
            if most < 0:
                return "none", None, dict(info, by="loops")
            atmost(heavy, most)
        if fewest is not None:
            least = fewest + math.factorial(n - 1) - 1 - hin
            if least > min(len(heavy), m - 1):
                return "none", None, dict(info, by="loops")
            if least > 0:
                cls.extend(CardEnc.atleast(lits=heavy, bound=least, vpool=pool, encoding=enc).clauses)
    info.update(by="sat")
    with Solver(name="cadical195", bootstrap_with=cls) as solver:
        while True:
            if time.time() - t0 > seconds:
                return "time", None, info
            solver.conf_budget(100_000)
            r = solver.solve_limited()
            if r is None:
                continue
            if not r:
                return "none", None, info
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
                assert sorted(new) == sorted(route) and cost_of(new, d, mu) <= target
                new = settle(R.string_of(new), n)
                s = R.string_of(new)
                c = counts(new)
                if cost_of(new, d, mu) <= target and (cap is None or c["Y"] <= cap) \
                        and (loops is None or c["X"] <= loops) and (fewest is None or c["X"] >= fewest) \
                        and s not in barred and not (sideways and s == old):
                    return "found", new, info
                solver.add_clause([-lit for lit in x.values() if lit in model])  # not this tour again
                continue
            for cyc in cycles:
                inside = set(cyc)
                solver.add_clause([lit for (u, v), lit in x.items() if u in inside and v not in inside])


def start_string(start: str) -> str:
    src, i = start.rsplit(":", 1)
    if src == "published":
        return RL.published()[int(i)]
    if src.endswith(".jsonl"):
        return [json.loads(x)["string"] for x in open(src) if '"string"' in x][int(i)]
    path = Path(src) if Path(src).exists() else ROOT / src
    for runs in RUNS if not path.exists() else ():  # a run of the walks' data, by its field `run`
        if runs.exists():
            taken = [r["string"] for r in map(json.loads, gzip.open(runs, "rt")) if r["run"] == src and "string" in r]
            if taken:
                return taken[int(i)]
    return FR.family(str(path))[int(i)]


def settle(s: str, n: int = 7) -> list:
    """The route of a string, taken again from the string it spells until that no longer changes."""
    while R.string_of(R.route_of(s, n)) != s:
        s = R.string_of(R.route_of(s, n))
    return R.route_of(s, n)


def walk(start: str, d: int, mu: int, size: int, seconds: float, steps: int, seed: int, out: str,
         cap: str | None = None, card: str = "mtotalizer", sideways: bool = False, loops: str | None = None) -> None:
    check_price(d, mu)
    R.card_encoding(card)
    route = settle(start_string(start))
    nb = R.neighbours(7)
    cycles = sorted(nb)
    rng = random.Random(seed)
    ymax = None if cap is None else (counts(route)["Y"] if cap == "start" else int(cap))
    lo, hi = (None, loops) if loops is None or ":" not in loops else loops.split(":")
    x0 = counts(route)["X"]
    xmax = None if hi is None else (x0 if hi == "start" else int(hi))
    xmin = None if lo is None else (x0 if lo == "start" else int(lo))
    if (xmax is not None and x0 > xmax) or (xmin is not None and x0 < xmin):
        raise ValueError(f"the start has {x0} loops, outside --loops {loops}")
    with open(out, "w") as fh:
        head = dict(step=0, start=start, D=d, MU=mu, size=size, seconds=seconds, seed=seed, cap=ymax,
                    **counts(route), cost=cost_of(route, d, mu))
        if card != "mtotalizer":
            head["card"] = card
        if sideways:
            head["sideways"] = True
        if xmax is not None:
            head["loops"] = xmax
        if xmin is not None:
            head["fewest_loops"] = xmin
        fh.write(json.dumps(head) + "\n")
        met = {R.string_of(route)}
        for step in range(1, steps + 1):
            cyc = rng.choice(cycles)
            region_seed = rng.randrange(10 ** 9)
            free = LS.region_of(cyc, size, nb, region_seed)
            t0 = time.time()
            status, new, info = resolve(route, free, d, mu, seconds, cap=ymax, card=card, loops=xmax, fewest=xmin)
            row = dict(step=step, cycle=cyc, region_seed=region_seed, status=status,
                       seconds=round(time.time() - t0, 2), **info)
            if status == "none" and sideways:
                t1 = time.time()
                side, new, info2 = resolve(route, free, d, mu, seconds, cap=ymax, card=card, sideways=True,
                                           barred=frozenset(met), loops=xmax, fewest=xmin)
                row.update(side=side, side_seconds=round(time.time() - t1, 2), side_by=info2.get("by"),
                           side_joins=info2.get("joins"))
                if side == "found":
                    status = row["status"] = "side"
            if status in ("found", "side"):
                route = new
                met.add(R.string_of(route))
                row.update(**counts(route), cost=cost_of(route, d, mu), string=R.string_of(route))
            fh.write(json.dumps(row) + "\n")
            fh.flush()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("start")
    ap.add_argument("d", type=int)
    ap.add_argument("mu", type=int)
    ap.add_argument("size", type=int)
    ap.add_argument("seconds", type=float)
    ap.add_argument("steps", type=int)
    ap.add_argument("seed", type=int)
    ap.add_argument("out")
    ap.add_argument("--cap", default=None, help="most letters of joins beyond two: a number, or 'start'")
    ap.add_argument("--loops", default=None,
                    help="HI or LO:HI: at most HI and at least LO loops X (the main path keeps 720 - 5 X 1-cycles); "
                    "each a number or 'start'")
    ap.add_argument("--card", choices=R.CARDS, default="mtotalizer", help="encoding of the budgets (issue 230)")
    ap.add_argument("--sideways", action="store_true",
                    help="after a proved 'none', move to another string of the same changed cost (issue 247)")
    a = ap.parse_args(argv)
    walk(a.start, a.d, a.mu, a.size, a.seconds, a.steps, a.seed, a.out, a.cap, a.card, a.sideways, a.loops)


if __name__ == "__main__":
    main()
