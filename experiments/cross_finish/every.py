"""List EVERY finish of a main path (not just one), or every way to complete a part of a finish.

The search is the one of superperm.forest.settle (branch on the 1-cycle with the fewest loops left, refuse a
loop that closes a cycle), but it does not stop at the first finish: it runs to its end and keeps them all.
"complete" means the list is proved complete (for the loops allowed).

usage: every.py ROUTE [CAP 50000000] [SYMBOLS barred from hopping, e.g. 5 or 2,4 | -] [MOST 100000]
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
from numba import njit

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm.kernel import tables  # noqa: E402
from superperm.routes import lay  # noqa: E402


@njit(cache=True)
def _search_all(oa, orr, ro, rn, onk, prio, cap, sols, NB):
    NR = onk.shape[0]
    no = oa.shape[0]
    cov = onk.copy()
    kill = np.zeros(no, np.int32)
    cn = np.zeros(NR, np.int32)
    par = np.full(NR, -1, np.int32)
    rem = 0
    for r in range(NR):
        if not onk[r]:
            rem += 1
            cn[r] = rn[r]
    D = rem // NB + 2
    sr = np.zeros(D, np.int32)
    si = np.zeros(D, np.int32)
    so = np.zeros(D, np.int32)
    dep = 0
    nodes = 0
    ns = 0
    sel = True
    while True:
        back = False
        found = -1
        if sel:
            if rem == 0:
                for i in range(dep):
                    sols[ns, i] = so[i]
                ns += 1
                if ns == sols.shape[0]:
                    return ns, nodes, 1
                back = True
            else:
                best = -1
                bc = 1 << 30
                bp = 0
                for r in range(NR):
                    if cov[r]:
                        continue
                    c = cn[r]
                    if c < bc or (c == bc and prio[r] < bp):
                        best = r
                        bc = c
                        bp = prio[r]
                        if c == 0:
                            break
                sr[dep] = best
                si[dep] = -1
                sel = False
        if not back:
            r = sr[dep]
            i = si[dep] + 1
            while i < rn[r]:
                o = ro[r, i]
                if kill[o] == 0:
                    x = oa[o]
                    while (not onk[x]) and cov[x]:
                        x = par[x]
                    ok = True
                    if not onk[x]:
                        for b in range(NB):
                            if orr[o, b] == x:
                                ok = False
                    if ok:
                        found = o
                        break
                i += 1
            si[dep] = i
            if found < 0:
                back = True
        if back:
            dep -= 1
            if dep < 0:
                return ns, nodes, 0
            o = so[dep]
            for b in range(NB - 1, -1, -1):
                c = orr[o, b]
                for j in range(rn[c]):
                    o2 = ro[c, j]
                    kill[o2] -= 1
                    if kill[o2] == 0:
                        for b2 in range(NB):
                            cn[orr[o2, b2]] += 1
                cov[c] = False
                par[c] = -1
            rem += NB
            sel = False
            continue
        o = found
        nodes += 1
        if nodes > cap:
            return ns, nodes, 2
        for b in range(NB):
            c = orr[o, b]
            cov[c] = True
            par[c] = oa[o]
            for j in range(rn[c]):
                o2 = ro[c, j]
                kill[o2] += 1
                if kill[o2] == 1:
                    for b2 in range(NB):
                        cn[orr[o2, b2]] -= 1
        rem -= NB
        so[dep] = o
        dep += 1
        sel = True


def enumerate_trees(hm, on, cap: int, most: int, seed: int = 0):
    """Every way to bring in all nodes that are not `on`, each exactly once, by rows of `hm` (a row hangs from
    one of its nodes and brings in the others) so that everything hangs together as a tree.
    -> (how: 0 complete, 1 reached `most`, 2 step cap reached; list of tuples of row numbers; steps)"""
    if most < 1:
        raise ValueError("most must be positive")
    left = len(on) - int(on.sum())
    if left == 0:
        return 0, [()], 0
    if len(hm) == 0:
        return 0, [], 0
    hm = np.asarray(hm, np.int32).reshape(len(hm), -1)
    no, S = len(on), hm.shape[1]
    if left % (S - 1):
        return 0, [], 0
    hang, brings, who = [], [], []
    for o, row in enumerate(hm):
        members = [int(c) for c in row]
        for a in [c for c in members if on[c]] or members:
            hang.append(a)
            brings.append([c for c in members if c != a])
            who.append(o)
    lists = [[] for _ in range(no)]
    for o, row in enumerate(brings):
        for c in row:
            lists[c].append(o)
    rn = np.array([len(x) for x in lists], np.int32)
    if (rn[~on] == 0).any():
        return 0, [], 0
    ro = np.full((no, rn.max()), -1, np.int32)
    rng = np.random.default_rng(seed)
    for c in range(no):
        ro[c, :rn[c]] = rng.permutation(np.array(lists[c], np.int32))
    depth = left // (S - 1)
    sols = np.zeros((most, depth + 2), np.int32)
    ns, nodes, how = _search_all(np.array(hang, np.int32), np.array(brings, np.int32), ro, rn, on,
                                 rng.permutation(no).astype(np.int32), int(cap), sols, S - 1)
    found = sorted({tuple(sorted(who[o] for o in sols[i, :depth])) for i in range(ns)})
    return int(how), found, int(nodes)


def _usable(text: str, barred, allowed, n: int, start, keep=()):
    """(tables, laid main path, usable loops as a boolean array over all 2-cycles)"""
    t = tables(n)
    L = lay(text, n, start)
    if L is None:
        raise ValueError("the main path meets a 1-cycle twice")
    hop = np.array([int(x[0]) for x in t.tc_names])
    hop -= hop.min()
    ok = np.ones(t.n_two_cycles, bool)
    ok[sorted(L.forbidden)] = False
    for b in barred:
        if not 0 <= b < n:
            raise ValueError("barred symbol outside the alphabet")
        ok[hop == b] = False
    # Bars and main-path restrictions apply to the whole finish. The allowed
    # mask below restricts additions only.
    if any(q < 0 or q >= len(ok) or not ok[q] for q in keep):
        raise ValueError("kept loop is invalid, barred or forbidden by the main path")
    if allowed is not None:
        mask = np.zeros(t.n_two_cycles, bool)
        additions = [int(q) for q in allowed]
        if any(q < 0 or q >= len(ok) for q in additions):
            raise ValueError("allowed loop outside the table")
        mask[additions] = True
        ok &= mask
    return t, L, ok


def every(text: str, barred=(), keep=(), cap: int = 50_000_000, most: int = 100_000, seed: int = 0, n: int = 7,
          start=0, allowed=None) -> dict:
    """Every finish of the main path that contains the loops `keep` and uses no loop of a barred symbol (counted
    from 0).  allowed: if given, only these loops may be added.  The kept loops need not hang on the main path:
    the 1-cycles they tie together are treated as one, so the kept loops may hang differently in the answers.
    -> dict(result "complete" | "full" (reached `most`) | "cap" (step cap reached), finishes, nodes, seconds)"""
    barred = tuple(barred)
    keep = sorted({int(q) for q in keep})
    t, L, ok = _usable(text, barred, allowed, n, start, keep)
    comp = np.arange(t.n_cycles)                           # tie the main path and the kept loops together

    def find(x):
        while comp[x] != x:
            comp[x] = comp[comp[x]]
            x = comp[x]
        return x

    root = int(L.cycles[0])
    for c in L.cycles:
        comp[find(int(c))] = find(root)
    for q in keep:
        ms = [find(int(c)) for c in t.tc_cycles[q]]
        if len(set(ms)) != len(ms):
            raise ValueError("the kept loops close a cycle")
        for m in ms[1:]:
            comp[find(m)] = find(ms[0])
    label = np.array([find(c) for c in range(t.n_cycles)])
    ids, node = np.unique(label, return_inverse=True)
    on = np.zeros(len(ids), bool)
    on[node[root]] = True
    ok[keep] = False
    rows_ = node[np.asarray(t.tc_cycles)]
    distinct = (np.sort(rows_, axis=1)[:, 1:] != np.sort(rows_, axis=1)[:, :-1]).all(axis=1)
    use = np.flatnonzero(ok & distinct)
    out = dict(route=text, barred=[b + 1 for b in barred], kept=len(keep), cap=int(cap))
    t0 = time.time()
    how, found, nodes = enumerate_trees(rows_[use], on, cap, most, seed)
    fins = sorted({tuple(sorted(keep + [int(use[o]) for o in sol])) for sol in found})
    return dict(out, result=("complete", "full", "cap")[how], finishes=[list(f) for f in fins], nodes=nodes,
                seconds=round(time.time() - t0, 1))


if __name__ == "__main__":
    text = sys.argv[1]
    cap = int(float(sys.argv[2])) if len(sys.argv) > 2 else 50_000_000
    barred = [int(c) - 1 for c in sys.argv[3].split(",")] if len(sys.argv) > 3 and sys.argv[3] != "-" else []
    most = int(sys.argv[4]) if len(sys.argv) > 4 else 100_000
    r = every(text, barred, cap=cap, most=most)
    print({k: v for k, v in r.items() if k != "finishes"}, "finishes:", len(r["finishes"]))
