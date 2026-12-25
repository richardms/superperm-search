"""Every reduced partition of a set of 1-cycles into at most R rows, with a quick lower bound for each.

    python experiments/set_walk/cover_enum.py ROUTE ROWS_FROM ROWS_TO TARGET [STEPS 1e10]

A reduced partition is one hopping symbol for every 1-cycle with the maximal runs as rows: the P(W) of section 4
of docs/set_walk.md.  The search goes depth first over exact covers by rows, pruned by the prices of the 1-cycles
(`rewalk.prices`), and drops a cover as soon as two of its rows could be joined.  At each complete partition it
counts the most links by a bipartite matching in which a whole 2-cycle may take its link in and its link out at
DIFFERENT 1-cycles.  That is an upper bound of M(P), so rows + L from it is a lower bound of rows(P) + L(P): a
partition whose quick bound is above TARGET allows no main path of cost TARGET.  The bound is weak (section 8 of
the note), and the number of partitions explodes with one row more than the fewest; the tool is exact and fast
on small sets.

Also `reach(S)`: the parts of a set between which no row step and no three-letter join leads, whatever the
hopping symbols.
"""
from __future__ import annotations

import collections
import sys
import time
from pathlib import Path

import numba as nb
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rewalk import D, N, _graph, lay, prices, rows_in  # noqa: E402
from superperm.routes import join_table  # noqa: E402

THREE = ("321", "231", "213", "132", "312")


def setup(S, order=None):
    """order: the 1-cycles in the order the search covers them (neighbours first finds dead ends early)"""
    cyc, w1i, nxt = _graph()
    S = sorted(int(c) for c in S)
    order = S if order is None else [int(c) for c in order]
    assert sorted(order) == S
    idx = {c: i for i, c in enumerate(order)}
    U, lp = prices(S)
    seen, rows = set(), []
    for e, run in rows_in(S):
        run = tuple(int(q) for q in run)
        ring = len(run) == N - 1 and int(nxt[run[-1]]) == run[0]
        if ring:
            k = run.index(min(run)); run = run[k:] + run[:k]
        if run in seen:
            continue
        seen.add(run); rows.append((run, ring))
    n, R = len(S), len(rows)
    states = -np.ones((R, N - 1), np.int32); members = -np.ones((R, N - 1), np.int32)
    rlen = np.zeros(R, np.int32); ring = np.zeros(R, np.bool_); rc = np.zeros(R, np.int64)
    for r, (run, g) in enumerate(rows):
        rlen[r] = len(run); ring[r] = g
        for j, q in enumerate(run):
            states[r, j] = q; members[r, j] = idx[int(cyc[q])]
        rc[r] = D - sum(U[int(cyc[q])] for q in run)
    assert rc.min() >= 0
    lists = [[] for _ in range(n)]
    for r in np.argsort(rc, kind="stable"):
        for j in range(rlen[r]):
            lists[members[r, j]].append(int(r))
    start = np.zeros(n + 1, np.int64)
    for i in range(n): start[i + 1] = start[i] + len(lists[i])
    lst = np.array([r for l in lists for r in l], np.int32)
    P = len(cyc)
    prv = np.zeros(P, np.int32); prv[np.asarray(nxt)] = np.arange(P, dtype=np.int32)
    cidx = -np.ones(P, np.int32)
    for q in range(P):
        c = int(cyc[q])
        if c in idx: cidx[q] = idx[c]
    tgt = np.zeros((P, len(THREE)), np.int32)
    for k, code in enumerate(THREE):
        tgt[:, k] = np.asarray(join_table(N, code))[np.asarray(w1i)]
    total = sum(U.values())
    return dict(n=n, states=states, members=members, rlen=rlen, ring=ring, rc=rc, start=start, lst=lst, prv=prv,
                nxt=np.asarray(nxt).astype(np.int32), cidx=cidx, tgt=tgt, total=total, lp=lp, rows=rows, S=S)


@nb.njit(cache=True)
def _links(k, chosen, states, rlen, ring, tgt, prv, entry_row, adj, mate, vis):
    """most links among the chosen rows (rings relaxed)"""
    for a in range(k):
        r = chosen[a]
        if ring[r]:
            for j in range(rlen[r]): entry_row[states[r, j]] = a
        else:
            entry_row[states[r, 0]] = a
    for a in range(k):
        r = chosen[a]
        for b in range(k): adj[a, b] = False
        if ring[r]:
            for j in range(rlen[r]):
                for c in range(tgt.shape[1]):
                    b = entry_row[tgt[states[r, j], c]]
                    if b >= 0: adj[a, b] = True
        else:
            last = states[r, rlen[r] - 1]
            for c in range(tgt.shape[1]):
                b = entry_row[tgt[last, c]]
                if b >= 0: adj[a, b] = True
    for a in range(k):
        r = chosen[a]
        if ring[r]:
            for j in range(rlen[r]): entry_row[states[r, j]] = -1
        else:
            entry_row[states[r, 0]] = -1
    for b in range(k): mate[b] = -1
    m = 0
    stack = np.empty(k + 1, np.int32); it = np.empty(k + 1, np.int32); par = np.empty(k, np.int32)
    for a0 in range(k):
        for b in range(k): vis[b] = False
        # iterative augmenting path (Kuhn)
        sp = 0; stack[0] = a0; it[0] = 0; found = -1
        while sp >= 0 and found < 0:
            a = stack[sp]; b = it[sp]
            while b < k and (not adj[a, b] or vis[b]): b += 1
            if b >= k:
                sp -= 1
                continue
            it[sp] = b + 1; vis[b] = True; par[sp] = b
            if mate[b] < 0:
                found = sp
            else:
                sp += 1; stack[sp] = mate[b]; it[sp] = 0
        if found >= 0:
            for d in range(found, -1, -1):
                mate[par[d]] = stack[d]
            m += 1
    return m


@nb.njit(cache=True)
def _enum(n, states, members, rlen, ring, rc, start, lst, prv, nxt, cidx, tgt, budget, R_lo, R_hi, target, node_cap,
          keep, hist, best):
    """hist[k, b]: reduced partitions with k rows and quick bound k + L = b (b capped); keep: those with bound <= target.
    Returns (nodes or -1 if the cap was hit, kept)."""
    state_of = -np.ones(n, np.int32)
    chosen = np.zeros(R_hi + 2, np.int32); pos = np.zeros(R_hi + 2, np.int64); piv = np.zeros(R_hi + 2, np.int32)
    spent = np.zeros(R_hi + 3, np.int64)
    entry_row = -np.ones(prv.shape[0], np.int32)
    adj = np.zeros((R_hi + 1, R_hi + 1), np.bool_); mate = np.zeros(R_hi + 1, np.int32); vis = np.zeros(R_hi + 1, np.bool_)
    depth, nodes, kept, covered = 0, 0, 0, 0
    piv[0] = 0; pos[0] = start[0]
    while depth >= 0:
        if covered == n:                                   # a leaf
            k = depth
            if k >= R_lo:
                m = _links(k, chosen, states, rlen, ring, tgt, prv, entry_row, adj, mate, vis)
                L = max(k - m, 1) - 1
                b = min(k + L, hist.shape[1] - 1)
                hist[k, b] += 1
                if k + L < best[0]: best[0] = k + L
                if k + L <= target and kept < keep.shape[0]:
                    for a in range(k): keep[kept, a] = chosen[a]
                    keep[kept, R_hi] = k; keep[kept, R_hi + 1] = L
                    kept += 1
            depth -= 1
            if depth >= 0:
                r = chosen[depth]
                for j in range(rlen[r]): state_of[members[r, j]] = -1
                covered -= rlen[r]
            continue
        i = piv[depth]
        took = False
        while pos[depth] < start[i + 1]:
            r = lst[pos[depth]]; pos[depth] += 1
            if spent[depth] + rc[r] > budget or depth >= R_hi: 
                if spent[depth] + rc[r] > budget: pos[depth] = start[i + 1]     # the list is sorted by rc
                continue
            ok = True
            for j in range(rlen[r]):
                if state_of[members[r, j]] >= 0: ok = False; break
            if not ok: continue
            if not ring[r]:
                p = prv[states[r, 0]]; ip = cidx[p]
                if ip >= 0 and state_of[ip] == p: continue
                t = nxt[states[r, rlen[r] - 1]]; it_ = cidx[t]
                if it_ >= 0 and state_of[it_] == t: continue
            nodes += 1
            if nodes > node_cap: return -1, kept
            for j in range(rlen[r]): state_of[members[r, j]] = states[r, j]
            covered += rlen[r]
            chosen[depth] = r; spent[depth + 1] = spent[depth] + rc[r]
            depth += 1
            if covered < n:
                i2 = i
                while state_of[i2] >= 0: i2 += 1
                piv[depth] = i2; pos[depth] = start[i2]
            took = True
            break
        if took: continue
        depth -= 1
        if depth >= 0:
            r = chosen[depth]
            for j in range(rlen[r]): state_of[members[r, j]] = -1
            covered -= rlen[r]
    return nodes, kept


def enumerate_partitions(S, R_lo, R_hi, target, node_cap=10**10, room=200000, order=None):
    g = setup(S, order)
    budget = R_hi * D - g["total"]
    keep = np.zeros((room, R_hi + 2), np.int32); hist = np.zeros((R_hi + 1, R_hi + 12), np.int64); best = np.array([10**6], np.int64)
    t0 = time.time()
    nodes, kept = _enum(g["n"], g["states"], g["members"], g["rlen"], g["ring"], g["rc"], g["start"], g["lst"], g["prv"],
                        g["nxt"], g["cidx"], g["tgt"], budget, R_lo, R_hi, target, node_cap, keep, hist, best)
    return dict(nodes=int(nodes), kept=int(kept), keep=keep[:kept], hist=hist, best=int(best[0]), seconds=round(time.time() - t0, 1), g=g)


def kept_partitions(res):
    """The partitions kept by `enumerate_partitions` as lists of rows (states in order, is a whole 2-cycle)."""
    rows, out = res["g"]["rows"], []
    for line in res["keep"]:
        k = int(line[-2])
        out.append([rows[int(r)] for r in line[:k]])
    return out


def reach(S, codes=THREE):
    """The parts of the set, largest first: two 1-cycles are in one part if a chain of row steps and three-letter
    joins (the given codes) leads from one to the other, with any hopping symbols.  Between two parts every main
    path needs a join of four letters or more."""
    cyc, w1i, nxt = _graph()
    S = sorted(int(c) for c in S)
    ins, par = set(S), {c: c for c in S}

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a

    J = [np.asarray(join_table(N, code)) for code in codes]
    for q in range(len(cyc)):
        c = int(cyc[q])
        if c not in ins:
            continue
        for t in [int(nxt[q])] + [int(j[int(w1i[q])]) for j in J]:
            d = int(cyc[t])
            if d in ins:
                par[find(c)] = find(d)
    parts = collections.defaultdict(list)
    for c in S:
        parts[find(c)].append(c)
    return sorted(parts.values(), key=len, reverse=True)


if __name__ == "__main__":
    route = sys.argv[1]; S = sorted(set(lay(route, N, 0).cycles))
    R_lo, R_hi, target = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    cap = int(float(sys.argv[5])) if len(sys.argv) > 5 else 10**10
    order = list(dict.fromkeys(int(c) for c in lay(route, N, 0).cycles))       # as the main path visits them
    res = enumerate_partitions(S, R_lo, R_hi, target, cap, order=order)
    h = res["hist"]
    print(len(S), "1-cycles,", len(res["g"]["rows"]), "rows, lp", res["g"]["lp"], "| nodes", res["nodes"], "kept", res["kept"], "least bound", res["best"], res["seconds"], "s")
    for k in range(h.shape[0]):
        if h[k].sum(): print("  rows", k, "partitions", int(h[k].sum()), "by bound:", {int(b): int(v) for b, v in enumerate(h[k]) if v})
