"""Can this main path be finished with loops, a given number of whole 3-cycles and a given number of loops with a hole?

usage: finish.py ROUTE THREES HOLES [SECONDS]

The model of experiments/mixed_finish/mixed.py (a tree of parts hung on the main path, SAT, the tree condition added
when an answer breaks it) with one more kind of part, the loop with a hole: the closed chain 5[231], five of the six
1-cycles of a 2-cycle, cost 6. "works" comes with a string built and checked. "dead" is a proof for these counts only.
Parts that share more than one 1-cycle exclude each other. Closed chains of other kinds are not tried."""
import itertools
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
for d in ("", "experiments/sat_finish", "experiments/chain_parts", "experiments/mirror_finish"):
    sys.path.insert(0, str(ROOT / d))
import parts  # noqa: E402
import satfin  # noqa: E402
from pysat.card import CardEnc, EncType  # noqa: E402
from pysat.solvers import Solver  # noqa: E402
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.kernel import tables  # noqa: E402
from superperm.routes import lay, route_to_string  # noqa: E402

T = tables(7)
POOL = {}


def pool(kind):
    """[(1-cycles, [(exits, laid walk), ...])] for every set of 1-cycles that the closed chain can take"""
    if kind not in POOL:
        sets = {}
        for s in range(T.n_perms):
            k = lay(kind, 7, s)
            if k is not None and k.closes:
                sets.setdefault(tuple(sorted(k.cycles)), {}).setdefault(frozenset(parts.exits_of(k)), k)
        POOL[kind] = [(c, list(w.items())) for c, w in sets.items()]
    return POOL[kind]


def build(kM, walks, loops):
    nxt = T.w1.copy()
    for q in loops:
        nxt[T.tc_exits[q]] = T.w2[T.tc_exits[q]]
    for k in [kM, *walks]:
        nxt[k.exits2] = T.w2[k.exits2]
        for a, b in k.joins.items():
            nxt[a] = b
        if k is not kM and k.end not in k.joins:
            nxt[k.end] = k.start
    route, seen, cur = [], np.zeros(T.n_perms, bool), kM.start
    while not seen[cur]:
        seen[cur] = True
        route.append(cur)
        if cur == kM.end:
            break
        cur = int(nxt[cur])
    if len(route) != T.n_perms:
        return None
    s = route_to_string(np.array(route), 7)
    return s if is_superpermutation(s, 7) else None


def finish(text, threes, holes, seconds=60.0, every=False):
    """-> dict(result "works" | "dead" | "open", string, parts, ...). every=True: lists all finishes as sets of parts;
    "open" then means that the time ran out and `answers` may not be all"""
    t0, kM = time.time(), lay(text, 7)
    answers = []
    done = lambda r, **kw: dict(result=r, seconds=round(time.time() - t0, 2), answers=answers, **kw)  # noqa: E731
    if kM is None:
        return done("dead", why="twice")
    on = np.zeros(T.n_cycles, bool)
    on[kM.cycles] = True
    out = set(parts.exits_of(kM))
    left = int((~on).sum()) - 29 * threes - 4 * holes
    if left < 0 or left % 5:
        return done("dead", why="count")
    ok = on[T.tc_cycles].sum(1) <= 1
    ok[np.unique(T.tc[np.array(sorted(out))])] = False
    use = np.flatnonzero(ok)
    hang, brings, who = satfin.options(T.tc_cycles[use], on)
    nl = len(hang)
    bring = [[] for _ in range(T.n_cycles)]                  # literals that bring a 1-cycle
    cls, top = [], nl
    for o, row in enumerate(brings):
        for c in row:
            bring[c].append(o + 1)
    groups = []                                              # (kind, 1-cycles, walks, used, {1-cycle: hangs there})
    for kind, number in (("66666", threes), ("5[231]", holes)):
        here = []
        for cycles, walks in pool(kind) if number else ():
            at = [c for c in cycles if on[c]]
            walks = [w for w in walks if not (out & w[0])]
            if len(at) > 1 or not walks:
                continue
            top += 1
            used, h = top, {}
            if at:
                h[at[0]] = used
                for c in cycles:
                    if c != at[0]:
                        bring[c].append(used)
            else:
                for c in cycles:
                    top += 2
                    h[c], b = top - 1, top
                    cls += [[-h[c], used], [-b, used], [-b, -h[c]], [-used, h[c], b]]
                    bring[c].append(b)
                cls.append([-used, *h.values()])
                cls += [[-a, -b] for a, b in itertools.combinations(h.values(), 2)]
            here.append((kind, cycles, walks, used, h))
        if len(here) < number:
            return done("dead", why="no place for " + kind)
        if number:
            lits = [g[3] for g in here]
            enc = CardEnc.equals(lits=lits, bound=number, top_id=top, encoding=EncType.seqcounter)
            cls += enc.clauses
            top = max(top, enc.nv)
        groups += here
    off = np.flatnonzero(~on)
    if any(not bring[c] for c in off):
        return done("dead", why="stranded")
    for c in off:                                            # exactly one part brings each 1-cycle
        enc = CardEnc.equals(lits=bring[c], bound=1, top_id=top, encoding=EncType.seqcounter if len(bring[c]) > 8 else EncType.pairwise)
        cls += enc.clauses
        top = max(top, enc.nv)
    inc = np.zeros((len(groups), T.n_cycles), np.int32)
    for i, g in enumerate(groups):
        inc[i, list(g[1])] = 1
    for i, j in zip(*np.nonzero(np.triu(inc @ inc.T > 1, 1))):
        cls.append([-groups[i][3], -groups[j][3]])
    loop = np.zeros((nl, T.n_cycles), np.int32)
    for o in range(nl):
        loop[o, [*brings[o], hang[o]]] = 1
    for i, o in zip(*np.nonzero(inc @ loop.T > 1)):
        cls.append([-groups[i][3], -int(o + 1)])
    with Solver(name="cadical195", bootstrap_with=cls) as s:
        cuts = solves = 0
        while True:
            if time.time() - t0 > seconds:                    # also between answers that break the tree condition
                return done("open", cuts=cuts, solves=solves)
            while True:
                s.conf_budget(5_000)
                r = s.solve_limited()
                if r is not None or time.time() - t0 > seconds:
                    break
            solves += 1
            if r is None:
                return done("open", cuts=cuts, solves=solves)
            if r is False:
                return done("works" if answers else "dead", why="search", cuts=cuts, solves=solves)
            true = {v for v in s.get_model() if v > 0}
            lo = [o for o in range(nl) if o + 1 in true]
            gs = [(g, next(c for c, v in g[4].items() if v in true)) for g in groups if g[3] in true]
            H = [hang[o] for o in lo] + [c for _, c in gs]
            B = [brings[o] for o in lo] + [[x for x in g[1] if x != c] for g, c in gs]
            bad = satfin.rings(range(len(H)), H, B, on)
            for U in bad:
                inside, lits = set(U), set()
                for c in U:
                    lits.update(v for v in bring[c] if v <= nl and hang[v - 1] not in inside)
                for g in groups:
                    if inside.intersection(g[1]):
                        lits.update(v for c, v in g[4].items() if c not in inside)
                s.add_clause(sorted(lits))
                cuts += 1
            if bad:
                continue
            loops, string = sorted(int(use[who[o]]) for o in lo), None
            for pick in itertools.product(*[g[2] for g, _ in gs]):
                if len(set().union(*[e for e, _ in pick])) == sum(len(e) for e, _ in pick):
                    string = build(kM, [k for _, k in pick], loops)
                    if string:
                        break
            if string:
                answers.append(dict(loops=loops, closed=[[g[0], list(map(int, g[1]))] for g, _ in gs], string=string))
                if not every:
                    return done("works", string=string, cuts=cuts, solves=solves)
            s.add_clause([-(o + 1) for o in lo] + [-g[3] for g, _ in gs])


if __name__ == "__main__":
    r = finish(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]) if len(sys.argv) > 4 else 60.0)
    print(json.dumps({k: v for k, v in r.items() if k != "answers"}))
