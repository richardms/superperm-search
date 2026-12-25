"""Exact finisher that lets every 1-cycle choose the loop that brings it in, and leaves open where a loop hangs.

`settle` of superperm/forest.py branches on (loop, the 1-cycle it hangs from): up to 35 choices for one 1-cycle.
Here a 1-cycle only chooses its loop (at most 7 choices).  A loop that is used needs exactly five of its six
1-cycles to choose it; the sixth is where it hangs, and it is fixed only when the search is forced to fix it:
  - a used loop with a 1-cycle on the main path, or with one 1-cycle that cannot choose it: the rest must choose it;
  - a used loop with five choosers: the sixth may not choose it;
  - an unused loop with two 1-cycles that cannot choose it (or one of them on the main path) is dead;
  - a 1-cycle with one loop left must choose it;
  - a closed ring of loops hanging from each other is refused as soon as it closes.
Works on any hypergraph given as (members of each hyperedge, on-path flags): the whole problem (repair.setup of
experiments/rule_finish) or
the mirror pairs (mirror.pair_problem).  "dead" is a proof; with count=True all finishes are counted.

Result: weaker than `settle`.  On the record's main path `settle` needs about 2,000 to 17,000 steps, this search
does not finish in 5 million; on Egan's 5,906 main paths in mirror pairs neither finishes.  Leaving the hanging
point open costs more propagation than it saves in choices.
"""
from __future__ import annotations

import sys

import numpy as np
from numba import njit

ASSIGN, EXCLUDE, EXEFF, USEEFF = 0, 1, 2, 3
T_B, T_DOM, T_NYES, T_NEX, T_DEAD, T_HANG = 0, 1, 2, 3, 4, 5


@njit(cache=True)
def _idx(vh, vn, v, u):
    for j in range(vn[v]):
        if vh[v, j] == u:
            return j
    return -1


@njit(cache=True)
def _acyclic(u, b, hang, on, NV):
    w = hang[u]
    for _ in range(NV + 1):
        if on[w]:
            return True
        ub = b[w]
        if ub < 0:
            return True
        if ub == u:
            return False
        w = hang[ub]
        if w < 0:
            return True
    return False


@njit(cache=True)
def _propagate(ops, nops, hm, vh, vn, on, b, dom, dsz, nyes, nex, root, dead, hang, tr, ntr):
    """ops: stack of (op, v, u).  Returns (ok, new trail length)."""
    NV = on.shape[0]
    S = hm.shape[1]
    while nops > 0:
        nops -= 1
        op, v, u = ops[nops, 0], ops[nops, 1], ops[nops, 2]
        if op == ASSIGN:
            if b[v] == u:
                continue
            if b[v] >= 0:
                return False, ntr
            j = _idx(vh, vn, v, u)
            if not dom[v, j]:
                return False, ntr
            b[v] = u
            tr[ntr, 0] = T_B; tr[ntr, 1] = v; ntr += 1
            nyes[u] += 1
            tr[ntr, 0] = T_NYES; tr[ntr, 1] = u; ntr += 1
            ops[nops, 0] = USEEFF; ops[nops, 1] = v; ops[nops, 2] = u; nops += 1
            for j2 in range(vn[v]):
                u2 = vh[v, j2]
                if u2 != u and dom[v, j2]:
                    dom[v, j2] = False
                    dsz[v] -= 1
                    tr[ntr, 0] = T_DOM; tr[ntr, 1] = v; tr[ntr, 2] = j2; ntr += 1
                    nex[u2] += 1
                    tr[ntr, 0] = T_NEX; tr[ntr, 1] = u2; ntr += 1
                    ops[nops, 0] = EXEFF; ops[nops, 1] = v; ops[nops, 2] = u2; nops += 1
        elif op == EXCLUDE:
            if b[v] == u:
                return False, ntr
            j = _idx(vh, vn, v, u)
            if not dom[v, j]:
                continue
            dom[v, j] = False
            dsz[v] -= 1
            tr[ntr, 0] = T_DOM; tr[ntr, 1] = v; tr[ntr, 2] = j; ntr += 1
            nex[u] += 1
            tr[ntr, 0] = T_NEX; tr[ntr, 1] = u; ntr += 1
            if dsz[v] == 0:
                return False, ntr
            ops[nops, 0] = EXEFF; ops[nops, 1] = v; ops[nops, 2] = u; nops += 1
            if dsz[v] == 1 and b[v] < 0:
                for j2 in range(vn[v]):
                    if dom[v, j2]:
                        ops[nops, 0] = ASSIGN; ops[nops, 1] = v; ops[nops, 2] = vh[v, j2]; nops += 1
        elif op == EXEFF:
            if dead[u]:
                continue
            if nyes[u] >= 1:
                if nex[u] + root[u] >= 2:
                    return False, ntr
                if hang[u] < 0:
                    hang[u] = v
                    tr[ntr, 0] = T_HANG; tr[ntr, 1] = u; ntr += 1
                    for i in range(S):
                        w = hm[u, i]
                        if w != v and b[w] < 0:
                            ops[nops, 0] = ASSIGN; ops[nops, 1] = w; ops[nops, 2] = u; nops += 1
                    if not _acyclic(u, b, hang, on, NV):
                        return False, ntr
            elif nex[u] + root[u] >= 2:
                dead[u] = True
                tr[ntr, 0] = T_DEAD; tr[ntr, 1] = u; ntr += 1
                for i in range(S):
                    w = hm[u, i]
                    if not on[w] and b[w] < 0 and dom[w, _idx(vh, vn, w, u)]:
                        ops[nops, 0] = EXCLUDE; ops[nops, 1] = w; ops[nops, 2] = u; nops += 1
        else:  # USEEFF: v has just chosen u
            if dead[u]:
                return False, ntr
            if nex[u] + root[u] >= 2:
                return False, ntr
            if nex[u] + root[u] == 1:
                if hang[u] < 0:
                    for i in range(S):
                        w = hm[u, i]
                        if b[w] != u and not on[w] and not dom[w, _idx(vh, vn, w, u)]:
                            hang[u] = w
                    tr[ntr, 0] = T_HANG; tr[ntr, 1] = u; ntr += 1
                h = hang[u]
                for i in range(S):
                    w = hm[u, i]
                    if w != h and b[w] < 0:
                        ops[nops, 0] = ASSIGN; ops[nops, 1] = w; ops[nops, 2] = u; nops += 1
                if not _acyclic(u, b, hang, on, NV):
                    return False, ntr
            elif nyes[u] == S - 1:
                for i in range(S):
                    w = hm[u, i]
                    if b[w] != u:
                        ops[nops, 0] = EXCLUDE; ops[nops, 1] = w; ops[nops, 2] = u; nops += 1
    return True, ntr


@njit(cache=True)
def _undo(tr, ntr, mark, b, dom, dsz, nyes, nex, dead, hang):
    while ntr > mark:
        ntr -= 1
        k, a = tr[ntr, 0], tr[ntr, 1]
        if k == T_B:
            b[a] = -1
        elif k == T_DOM:
            dom[a, tr[ntr, 2]] = True
            dsz[a] += 1
        elif k == T_NYES:
            nyes[a] -= 1
        elif k == T_NEX:
            nex[a] -= 1
        elif k == T_DEAD:
            dead[a] = False
        else:
            hang[a] = -1
    return ntr


@njit(cache=True)
def _csp(hm, vh, vn, on, cap, seed, count, out_b, out_hang):
    """-> (status, nodes, solutions): status 1 = finish found (in out_b/out_hang), 0 = none (exhausted), -2 = cap reached."""
    np.random.seed(seed)
    NV = on.shape[0]
    U, S = hm.shape
    md = vh.shape[1]
    b = np.full(NV, -1, np.int32)
    dom = np.zeros((NV, md), np.bool_)
    dsz = np.zeros(NV, np.int32)
    root = np.zeros(U, np.int32)
    hang = np.full(U, -1, np.int32)
    nyes = np.zeros(U, np.int32)
    nex = np.zeros(U, np.int32)
    dead = np.zeros(U, np.bool_)
    for u in range(U):
        for i in range(S):
            if on[hm[u, i]]:
                root[u] += 1
                hang[u] = hm[u, i]
    noff = 0
    for v in range(NV):
        if not on[v]:
            noff += 1
            for j in range(vn[v]):
                dom[v, j] = True
            dsz[v] = vn[v]
    prio = np.random.permutation(NV)
    vorder = np.random.permutation(U)
    tr = np.zeros((40 * (NV + U) + 1000, 3), np.int32)
    ntr = 0
    ops = np.zeros((20 * (NV + U) + 1000, 3), np.int32)
    lv_v = np.zeros(NV + 2, np.int32)
    lv_u = np.zeros(NV + 2, np.int32)
    lv_m = np.zeros(NV + 2, np.int32)
    depth = 0
    nodes = 0
    sols = 0
    # initial propagation: 1-cycles with one loop, loops that are dead from the start
    nops = 0
    for u in range(U):
        if root[u] >= 2:
            for i in range(S):
                w = hm[u, i]
                if not on[w]:
                    ops[nops, 0] = EXCLUDE; ops[nops, 1] = w; ops[nops, 2] = u; nops += 1
    for v in range(NV):
        if not on[v]:
            if dsz[v] == 0:
                return 0, nodes, sols
            if dsz[v] == 1:
                ops[nops, 0] = ASSIGN; ops[nops, 1] = v; ops[nops, 2] = vh[v, 0]; nops += 1
    ok, ntr = _propagate(ops, nops, hm, vh, vn, on, b, dom, dsz, nyes, nex, root, dead, hang, tr, ntr)
    if not ok:
        return 0, nodes, sols
    while True:
        # choose the 1-cycle with the fewest loops left; ties: most room around it (Teodorescu's tie-break), then random
        best = -1
        bc = 1 << 30
        bs = -1
        bp = 0
        for v in range(NV):
            if on[v] or b[v] >= 0:
                continue
            c = dsz[v]
            if c > bc:
                continue
            sc = 0
            if c == bc or c < bc:
                for j in range(vn[v]):
                    if dom[v, j]:
                        u = vh[v, j]
                        for i in range(S):
                            w = hm[u, i]
                            if not on[w] and b[w] < 0:
                                sc += dsz[w]
            if c < bc or sc > bs or (sc == bs and prio[v] < bp):
                best = v; bc = c; bs = sc; bp = prio[v]
        ok = True
        if best < 0:
            sols += 1
            if sols == 1:
                for v in range(NV):
                    out_b[v] = b[v]
                for u in range(U):
                    out_hang[u] = hang[u]
            if not count:
                return 1, nodes, sols
            ok = False
        else:
            v = best
            # value: a loop already in use first, then the one with the most room, random among equals
            bu = -1
            bsc = -1
            for j in range(vn[v]):
                if dom[v, j]:
                    u = vh[v, j]
                    sc = 1000 * (1 if nyes[u] > 0 else 0) + (vorder[u] % 997)
                    if sc > bsc:
                        bsc = sc; bu = u
            lv_v[depth] = v; lv_u[depth] = bu; lv_m[depth] = ntr
            depth += 1
            nodes += 1
            if nodes > cap:
                return -2, nodes, sols
            ops[0, 0] = ASSIGN; ops[0, 1] = v; ops[0, 2] = bu
            ok, ntr = _propagate(ops, 1, hm, vh, vn, on, b, dom, dsz, nyes, nex, root, dead, hang, tr, ntr)
        while not ok:
            if depth == 0:
                return (1 if sols > 0 else 0), nodes, sols
            depth -= 1
            ntr = _undo(tr, ntr, lv_m[depth], b, dom, dsz, nyes, nex, dead, hang)
            ops[0, 0] = EXCLUDE; ops[0, 1] = lv_v[depth]; ops[0, 2] = lv_u[depth]
            ok, ntr = _propagate(ops, 1, hm, vh, vn, on, b, dom, dsz, nyes, nex, root, dead, hang, tr, ntr)


def solve_h(hm, on, cap=10_000_000, seed=0, count=False):
    """-> ("works", [(hyperedge, hang)], nodes, solutions) / ("dead", None, nodes, 0) / ("open", None, nodes, solutions)"""
    U = len(hm)
    NV = len(on)
    lists = [[] for _ in range(NV)]
    for o, row in enumerate(hm):
        for c in row:
            lists[int(c)].append(o)
    vn = np.array([len(x) for x in lists], np.int32)
    vh = np.full((NV, max(1, int(vn.max()))), -1, np.int32)
    for c in range(NV):
        vh[c, :vn[c]] = lists[c]
    out_b = np.zeros(NV, np.int32)
    out_h = np.zeros(U, np.int32)
    st, nodes, sols = _csp(hm.astype(np.int32), vh, vn, on.astype(np.bool_), cap, seed, count, out_b, out_h)
    if st == -2:
        return "open", None, int(nodes), int(sols)
    if st == 0:
        return "dead", None, int(nodes), 0
    used = sorted({int(u) for v, u in enumerate(out_b) if not on[v]})
    return "works", [(u, int(out_h[u])) for u in used], int(nodes), int(sols)
