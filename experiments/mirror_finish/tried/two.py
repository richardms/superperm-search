"""Two-level exact finisher: first decide which loops hang directly on the main path, then finish the rest.

On one of Egan's finishes (20 loops on the main path) the search of `settle` finishes the rest in about a
thousand steps once those 20 are given.  So the first level is searched on its own: every 1-cycle next to the path either chooses a loop that hangs on the
path, or is marked as not brought in from the path.  When that is settled for all of them, the rest goes to the
search of `settle` with a small node cap.  A rest that runs into the cap is counted in `capped`; if it is 0 and
nothing is found, that is a proof that there is no finish.

Result: a wrong first level is refuted in about 17 steps, but there are far too many first levels (300,000 tried
in 40 seconds on `56664666466466646665` without a finish).  A short look-ahead at every node (`cap_probe`) cuts
many nodes and costs more than it saves.  The other finishes have fewer loops on the main path (4 to 12), and
for those the rest is hard even when the first level is given (given_levels.py), so the idea does not carry.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from numba import njit

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from lazy import ASSIGN, EXCLUDE, _propagate, _undo  # noqa: E402
from superperm.forest import _search  # noqa: E402


@njit(cache=True)
def _rest(hm, vh, vn, on, b, dom, root, dead, hang, nyes, prio, cap, oa, ou, orr, rn, ro, onk, sol):
    """The search of settle on what is left.  Reached = main path and the loops that hang on it and are complete.
    A loop that some 1-cycles have already chosen stays in, with only the hanging points still allowed.
    -> (depth or -1 dead or -2 cap, nodes, number of options)"""
    NV = on.shape[0]
    U, S = hm.shape
    NB = S - 1
    no = 0
    for v in range(NV):
        rn[v] = 0
        onk[v] = on[v] or (b[v] >= 0 and root[b[v]] == 1)
    for u in range(U):
        if dead[u] or root[u] >= 2:
            continue
        if root[u] == 1 and nyes[u] > 0:
            continue                      # complete: its 1-cycles are reached
        for i in range(S):
            a = hm[u, i]
            if root[u] == 1 and not on[a]:
                continue
            if hang[u] >= 0 and a != hang[u]:
                continue
            if b[a] == u:
                continue
            good = True
            for i2 in range(S):
                w = hm[u, i2]
                if w == a:
                    continue
                if onk[w]:
                    good = False
                    break
                if b[w] == u:
                    continue
                if b[w] >= 0:
                    good = False
                    break
                jj = -1
                for j in range(vn[w]):
                    if vh[w, j] == u:
                        jj = j
                if not dom[w, jj]:
                    good = False
                    break
            if not good:
                continue
            k = 0
            for i2 in range(S):
                w = hm[u, i2]
                if w != a:
                    orr[no, k] = w
                    k += 1
                    ro[w, rn[w]] = no
                    rn[w] += 1
            oa[no] = a
            ou[no] = u
            no += 1
    left = 0
    for v in range(NV):
        if not onk[v]:
            left += 1
            if rn[v] == 0:
                return -1, 0, no
    if left == 0:
        return 0, 0, no
    d, nd = _search(oa[:no], orr[:no], ro, rn, onk, prio, cap, sol, NB)
    return d, nd, no


@njit(cache=True)
def _two(hm, vh, vn, on, cap_leaves, cap_rest, cap_probe, seed, count, out_b, out_hang, stats):
    np.random.seed(seed)
    NV = on.shape[0]
    U, S = hm.shape
    NB = S - 1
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
    for v in range(NV):
        if not on[v]:
            for j in range(vn[v]):
                dom[v, j] = True
            dsz[v] = vn[v]
    prio = np.random.permutation(NV).astype(np.int32)
    vorder = np.random.permutation(U)
    tr = np.zeros((40 * (NV + U) + 1000, 3), np.int32)
    ntr = 0
    ops = np.zeros((20 * (NV + U) + 1000, 3), np.int32)
    lv_v = np.zeros(NV + 2, np.int32)
    lv_u = np.zeros(NV + 2, np.int32)
    lv_m = np.zeros(NV + 2, np.int32)
    depth = 0
    nodes = 0
    leaves = 0
    sols = 0
    capped = 0
    rest_nodes = 0
    probe_cut = 0
    MO = U * S
    oa = np.zeros(MO, np.int32)
    ou = np.zeros(MO, np.int32)
    orr = np.zeros((MO, NB), np.int32)
    rn = np.zeros(NV, np.int32)
    ro = np.full((NV, md * NB + 1), -1, np.int32)
    onk = np.zeros(NV, np.bool_)
    sol = np.zeros(NV, np.int32)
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
                return 0
            if dsz[v] == 1:
                ops[nops, 0] = ASSIGN; ops[nops, 1] = v; ops[nops, 2] = vh[v, 0]; nops += 1
    ok, ntr = _propagate(ops, nops, hm, vh, vn, on, b, dom, dsz, nyes, nex, root, dead, hang, tr, ntr)
    if not ok:
        return 0
    status = 0
    while True:
        best = -1
        bk = 1 << 30
        bu = -1
        for v in range(NV):
            if on[v] or b[v] >= 0:
                continue
            nr = 0
            cu = -1
            cs = -1
            for j in range(vn[v]):
                if dom[v, j]:
                    u = vh[v, j]
                    if root[u] == 1:
                        nr += 1
                        if vorder[u] > cs:
                            cs = vorder[u]; cu = u
            if nr == 0:
                continue
            key = dsz[v] * 1000 + prio[v] % 1000
            if key < bk:
                bk = key; best = v; bu = cu
        ok = True
        leaf = best < 0
        d = -2
        if leaf or cap_probe > 0:
            d, nd, no = _rest(hm, vh, vn, on, b, dom, root, dead, hang, nyes, prio, cap_rest if leaf else cap_probe,
                              oa, ou, orr, rn, ro, onk, sol)
            rest_nodes += nd
            if leaf:
                leaves += 1
                if d == -2:
                    capped += 1
            elif d == -1:
                probe_cut += 1
            if d >= 0:
                sols += 1
                if sols == 1:
                    for v in range(NV):
                        out_b[v] = b[v]
                    for u in range(U):
                        out_hang[u] = hang[u] if nyes[u] > 0 else -1
                    for i in range(d):
                        o = sol[i]
                        out_hang[ou[o]] = oa[o]
                        for k in range(NB):
                            out_b[orr[o, k]] = ou[o]
                if not count:
                    status = 1
                    break
                if not leaf:
                    d = -2          # counting: a finish found by a probe is counted again below, so only leaves count
                    sols -= 1
            if leaf or d == -1:
                ok = False
            if leaves >= cap_leaves or nodes >= 50 * cap_leaves:
                status = -2
                break
        if ok:
            lv_v[depth] = best; lv_u[depth] = bu; lv_m[depth] = ntr
            depth += 1
            nodes += 1
            ops[0, 0] = ASSIGN; ops[0, 1] = best; ops[0, 2] = bu
            ok, ntr = _propagate(ops, 1, hm, vh, vn, on, b, dom, dsz, nyes, nex, root, dead, hang, tr, ntr)
        done = False
        while not ok:
            if depth == 0:
                done = True
                break
            depth -= 1
            ntr = _undo(tr, ntr, lv_m[depth], b, dom, dsz, nyes, nex, dead, hang)
            ops[0, 0] = EXCLUDE; ops[0, 1] = lv_v[depth]; ops[0, 2] = lv_u[depth]
            ok, ntr = _propagate(ops, 1, hm, vh, vn, on, b, dom, dsz, nyes, nex, root, dead, hang, tr, ntr)
        if done:
            status = 1 if sols > 0 else 0
            break
    stats[0] = nodes; stats[1] = leaves; stats[2] = sols; stats[3] = capped; stats[4] = rest_nodes; stats[5] = probe_cut
    return status


def solve_two(hm, on, cap_leaves=1_000_000, cap_rest=20_000, seed=0, count=False, cap_probe=0):
    """-> (result, [(hyperedge, hang)] or None, facts)   result: works / dead / open"""
    U, NV = len(hm), len(on)
    lists = [[] for _ in range(NV)]
    for o, row in enumerate(hm):
        for c in row:
            lists[int(c)].append(o)
    vn = np.array([len(x) for x in lists], np.int32)
    vh = np.full((NV, max(1, int(vn.max()))), -1, np.int32)
    for c in range(NV):
        vh[c, :vn[c]] = lists[c]
    out_b = np.zeros(NV, np.int32)
    out_h = np.full(U, -1, np.int32)
    stats = np.zeros(6, np.int64)
    st = _two(hm.astype(np.int32), vh, vn, on.astype(np.bool_), cap_leaves, cap_rest, cap_probe, seed, count, out_b, out_h, stats)
    facts = dict(nodes=int(stats[0]), leaves=int(stats[1]), finishes=int(stats[2]), capped=int(stats[3]), rest_nodes=int(stats[4]), probe_cut=int(stats[5]))
    if st == 1:
        used = sorted({int(u) for v, u in enumerate(out_b) if not on[v]})
        return "works", [(u, int(out_h[u])) for u in used], facts
    if st == 0 and facts["capped"] == 0:
        return "dead", None, facts
    return "open", None, facts
