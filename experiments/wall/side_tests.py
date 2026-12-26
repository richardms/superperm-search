"""Side tests of issue 151 on single main paths: can the hard finish problems of the wall be made cheaper?

    python experiments/wall/side_tests.py cubes ROUTE CUBES SECONDS
    python experiments/wall/side_tests.py table ROUTE CAP
    python experiments/wall/side_tests.py solvers ROUTE SECONDS

cubes:   the cover model of the SAT finisher (experiments/sat_finish/satfin.py, any finish) is split into at least
         CUBES parts by the first levels of the fewest-options rule (each part fixes the options of one branch),
         and the parts are solved one after the other in one CaDiCaL with assumptions. Printed with the time of
         one solve of the whole model.
table:   a plain exact-cover search with the fewest-options rule (no tree check), without and with a table of the
         covered sets already proved to have no cover (two 64-bit Zobrist hashes). Prints steps, table hits and
         seconds of both; they search the same tree, so the steps compare directly.
solvers: the same clauses in CaDiCaL 1.9.5, Glucose 4, MapleChrono and MiniSat 2.2, and in CaDiCaL with the count
         of chosen options added (exactly off-path 1-cycles / 5 of them, totalizer encoding).

A satisfiable answer (a cover) is reported as such; the wall's cases used here are all dead.
"""
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit

ROOT = Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "experiments" / "sat_finish", ROOT / "experiments" / "never_hop",
          ROOT / "experiments" / "mirror_finish"):
    sys.path.insert(0, str(p))
from satfin import clauses, full  # noqa: E402


def model(text):
    hm, on, use = full(text)
    return clauses(hm, on), np.asarray(on, bool)


def solve(cls, name, seconds, assumptions=(), solver=None):
    """-> (True / False / None, seconds) with a conflict budget loop for the solvers that have one."""
    from pysat.solvers import Solver
    s = solver or Solver(name=name, bootstrap_with=cls)
    t0 = time.time()
    r = None
    try:
        if name in ("minisat22", "glucose4", "maplechrono", "cadical195"):
            while time.time() - t0 < seconds:
                s.conf_budget(20000)
                r = s.solve_limited(assumptions=list(assumptions))
                if r is not None:
                    break
        else:
            r = s.solve(assumptions=list(assumptions))
    finally:
        if solver is None:
            s.delete()
    return r, round(time.time() - t0, 1)


def split(info, on, want):
    """Branches of the first levels of the fewest-options rule until there are at least `want`
    (or the tree ends). -> list of option tuples; branches with an uncoverable 1-cycle are left out."""
    cls, hang, brings, who, lists = info
    off = [c for c in range(len(on)) if not on[c]]
    sets = [frozenset(b) for b in brings]
    front = [((), frozenset())]
    while len(front) < want:
        new, grew = [], False
        for chosen, cov in front:
            best = None
            for c in off:
                if c in cov:
                    continue
                opts = [o for o in lists[c] if not (sets[o] & cov)]
                if best is None or len(opts) < len(best):
                    best = opts
                    if len(opts) == 0:
                        break
            if best is None:
                new.append((chosen, cov))
                continue
            grew = True
            new += [(chosen + (o,), cov | sets[o]) for o in best]
        front = new
        if not grew or not front:
            break
    return [c for c, _ in front]


def cubes(text, want, seconds):
    from pysat.solvers import Solver
    info, on = model(text)
    t0 = time.time()
    parts = split(info, on, want)
    t_split = round(time.time() - t0, 1)
    s = Solver(name="cadical195", bootstrap_with=info[0])
    t1 = time.time()
    res = False
    for c in parts:
        r, _ = solve(None, "cadical195", seconds - (time.time() - t1), [o + 1 for o in c], solver=s)
        if r is None:
            res = None
            break
        if r:
            res = True
            break
    t_parts = round(time.time() - t1, 1)
    s.delete()
    whole, t_whole = solve(info[0], "cadical195", seconds)
    return dict(parts=len(parts), split_seconds=t_split, parts_result=res, parts_seconds=t_parts,
                whole_result=whole, whole_seconds=t_whole)


def cover_problem(text):
    """The off-path 1-cycles as items 0..N-1 and the options as 5-sets of them (no tree check)."""
    hm, on, use = full(text)
    on = np.asarray(on, bool)
    off = np.flatnonzero(~on)
    idx = -np.ones(len(on), np.int64)
    idx[off] = np.arange(len(off))
    opts = set()
    for row in hm:
        members = [int(c) for c in row]
        onm = [c for c in members if on[c]]
        if len(onm) > 1:
            continue
        for a in (onm or members):
            b = [int(idx[c]) for c in members if c != a]
            if min(b) >= 0:
                opts.add(tuple(sorted(b)))
    opt = np.array(sorted(opts), np.int64)
    N = len(off)
    lists = [[] for _ in range(N)]
    for o, r in enumerate(opt):
        for j in r:
            lists[j].append(o)
    ostart = np.zeros(N + 1, np.int64)
    ostart[1:] = np.cumsum([len(x) for x in lists])
    olist = np.array([o for x in lists for o in x], np.int64)
    return opt, ostart, olist, N


@njit(cache=True)
def _cover_search(opt, ostart, olist, N, z1, z2, cap, use_table, tabbits):
    """-> (0 dead / 1 cover / 2 cap reached, steps, table hits, table entries)."""
    K = opt.shape[0]
    W = opt.shape[1]
    covered = np.zeros(N, np.bool_)
    alive = np.ones(K, np.bool_)
    cnt = np.zeros(N, np.int64)
    for o in range(K):
        for t in range(W):
            cnt[opt[o, t]] += 1
    trail = np.empty(K, np.int64)
    tp = 0
    maxd = N // W + 2
    st_item = np.zeros(maxd, np.int64)
    st_pos = np.zeros(maxd, np.int64)
    st_trail = np.zeros(maxd, np.int64)
    st_opt = np.full(maxd, -1, np.int64)
    size = (1 << tabbits) if use_table else 1     # no table memory for the plain search
    mask = np.uint64(size - 1)
    tab1 = np.zeros(size, np.uint64)
    tab2 = np.zeros(size, np.uint64)
    stored = 0
    limit = int(size * 0.7)
    h1 = np.uint64(0)
    h2 = np.uint64(0)
    one = np.uint64(1)
    ncov = 0
    nodes = 0
    hits = 0
    d = 0
    while True:
        nodes += 1
        if ncov == N:
            return 1, nodes, hits, stored
        if nodes > cap:
            return 2, nodes, hits, stored
        dead_now = False
        if use_table:
            k1 = h1 | one
            hp = np.int64(h1 & mask)
            while tab1[hp] != 0:
                if tab1[hp] == k1 and tab2[hp] == h2:
                    dead_now = True
                    break
                hp = (hp + 1) & (size - 1)
            if dead_now:
                hits += 1
        if not dead_now:
            best = -1
            bc = 1 << 40
            for i in range(N):
                if not covered[i] and cnt[i] < bc:
                    bc = cnt[i]
                    best = i
                    if bc == 0:
                        break
            if bc == 0:
                dead_now = True
            else:
                st_item[d] = best
                st_pos[d] = ostart[best]
        while True:
            if dead_now:
                if d == 0:
                    return 0, nodes, hits, stored
                d -= 1
                o = st_opt[d]
                while tp > st_trail[d]:
                    tp -= 1
                    o2 = trail[tp]
                    alive[o2] = True
                    for t in range(W):
                        cnt[opt[o2, t]] += 1
                for t in range(W):
                    j = opt[o, t]
                    covered[j] = False
                    ncov -= 1
                    h1 ^= z1[j]
                    h2 ^= z2[j]
                dead_now = False
            i = st_item[d]
            p = st_pos[d]
            fo = -1
            while p < ostart[i + 1]:
                o = olist[p]
                p += 1
                if alive[o]:
                    fo = o
                    break
            st_pos[d] = p
            if fo < 0:
                if use_table and stored < limit:
                    k1 = h1 | one
                    hq = np.int64(h1 & mask)
                    while tab1[hq] != 0:
                        hq = (hq + 1) & (size - 1)
                    tab1[hq] = k1
                    tab2[hq] = h2
                    stored += 1
                dead_now = True
                continue
            st_opt[d] = fo
            st_trail[d] = tp
            for t in range(W):
                j = opt[fo, t]
                covered[j] = True
                ncov += 1
                h1 ^= z1[j]
                h2 ^= z2[j]
                for q2 in range(ostart[j], ostart[j + 1]):
                    o2 = olist[q2]
                    if alive[o2]:
                        alive[o2] = False
                        trail[tp] = o2
                        tp += 1
                        for t2 in range(W):
                            cnt[opt[o2, t2]] -= 1
            d += 1
            break


def table(text, cap, tabbits=26):
    opt, ostart, olist, N = cover_problem(text)
    rng = np.random.default_rng(7)
    z1 = rng.integers(1, 2**63, N, dtype=np.int64).astype(np.uint64) * np.uint64(2) + np.uint64(1)
    z2 = rng.integers(1, 2**63, N, dtype=np.int64).astype(np.uint64)
    out = dict(items=N, options=len(opt))
    for name, use in (("plain", False), ("table", True)):
        t0 = time.time()
        res, nodes, hits, stored = _cover_search(opt, ostart, olist, N, z1, z2, cap, use, tabbits)
        out[name] = dict(result=["dead", "cover", "open"][res], steps=int(nodes), hits=int(hits),
                         entries=int(stored), seconds=round(time.time() - t0, 1))
    return out


def solvers(text, seconds):
    from pysat.card import CardEnc, EncType
    info, on = model(text)
    cls, hang = info[0], info[1]
    out = {}
    for name in ("cadical195", "glucose4", "maplechrono", "minisat22"):
        out[name] = solve(cls, name, seconds)
    card = CardEnc.equals(lits=list(range(1, len(hang) + 1)), bound=int((~on).sum()) // 5, top_id=len(hang),
                          encoding=EncType.totalizer)
    out["cadical195 with the count"] = solve(cls + card.clauses, "cadical195", seconds)
    return out


if __name__ == "__main__":
    what, route = sys.argv[1], sys.argv[2]
    if what == "cubes":
        print(cubes(route, int(sys.argv[3]), float(sys.argv[4])))
    elif what == "table":
        print(table(route, int(float(sys.argv[3]))))
    elif what == "solvers":
        print(solvers(route, float(sys.argv[3])))
