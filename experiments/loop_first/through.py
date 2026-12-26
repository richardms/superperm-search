"""Loop-first search (issue 51): fix a set of whole loops, then list every main path through exactly what is left.

A finish is a set F of whole 2-cycles (loops).  Join two of its loops when they share a 1-cycle: each group of
F's loops then hangs from exactly one 1-cycle of the main path (pull request 58), and every 1-cycle outside the
loops of F is on the main path.  So the main path visits every 1-cycle outside F's loops, exactly one 1-cycle of
each group, and nothing else: target = (1-cycles outside F) + (groups) 1-cycles in all.  Its value is then
target - 5 x (rows + extra join letters); value 15 gives a string of 5,905, value 20 one of 5,904.

The search grows main paths row by row from permutation 0 as experiments/every_path/allpaths.py does (the same
tables, rows and joins), but a row may only lay 1-cycles outside F's loops that are not yet on the path, or one
1-cycle of a group that has none yet.  It is cut when the 1-cycles left cannot be laid in the rows the value
allows.  Every main path found is checked with build_string and the superpermutation test.

    python experiments/loop_first/through.py FINISHES.jsonl OUT.jsonl [JOINS 321,312,231,132,213,4321] [ROWS 6543]
        [VMIN 15] [CAP 2e8] [ENDS 1000] [TAIL 1000]

FINISHES: lines with `route` and `finishes` (lists of loop numbers, as data/cross_finish/every_finish_5905.jsonl).
OUT: one line per finish: its loops' groups, the target, steps, and every main path found with its length.
ENDS, TAIL: rows of 5 and the joins other than 321 and 4321 (what the wider make adds to the record's) are taken
only in the first ENDS rows or once at most TAIL 1-cycles are left; 8 and 42 hold all 91 known main paths of 5,905.

search(..., cut=True) adds a look-ahead (every free 1-cycle must still lie in a possible row); it ignores ENDS and
TAIL and was no gain: on the record's make it took 16% fewer steps but 18 times the time.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "every_path"))
sys.path.insert(0, str(ROOT / "experiments" / "powers"))

from allpaths import gains, tables  # noqa: E402
from powers import join_codes, tag  # noqa: E402
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.routes import build_string, parse  # noqa: E402

N = 7


@njit(cache=True)
def _through(joins, rows, mmax, vmin, gain, jt, cost, cyc, w1i, w2, comp, ncomp, target, cap, out, wide_j, wide_r,
             ends, tail, start):
    """comp[c] = -1 for a 1-cycle outside F's loops, else its group.  out[i] = rows, value, then (join, row) ...
    A join with wide_j[j] or a row with wide_r[d] (the wider make's extras) is taken only in the first `ends` rows
    or once at most `tail` 1-cycles are left to lay.  Returns (found, nodes, overflow, capped)."""
    nj, nr = len(joins), len(rows)
    nc = comp.shape[0]
    seen = np.zeros(nc, np.uint8)
    hit = np.zeros(max(ncomp, 1), np.int32)
    xs = np.zeros(mmax + 1, np.int32)
    vs = np.zeros(mmax + 1, np.int32)
    ps = np.zeros(mmax + 1, np.int32)
    cs = np.zeros(mmax + 1, np.int32)
    ji = np.zeros(mmax + 1, np.int32)
    di = np.zeros(mmax + 1, np.int32)
    nl = np.zeros(mmax + 1, np.int32)
    laid = np.zeros((mmax + 1, 6), np.int32)
    jsel = np.zeros(mmax + 1, np.int32)
    dsel = np.zeros(mmax + 1, np.int32)
    depth, n, nodes, over = 0, 0, 0, False
    xs[0], vs[0], ps[0], cs[0], ji[0], di[0] = 0, 0, 0, 0, 0, -1
    while depth >= 0:
        for i in range(nl[depth]):                     # take the row of this level back
            c = laid[depth, i]
            seen[c] = 0
            if comp[c] >= 0:
                hit[comp[c]] -= 1
        nl[depth] = 0
        di[depth] += 1
        if di[depth] == nr:
            di[depth] = 0
            ji[depth] += 1
        if ji[depth] >= (1 if depth == 0 else nj):
            depth -= 1
            continue
        j, d = joins[ji[depth]], rows[di[depth]]
        if depth >= ends and target - ps[depth] > tail and ((depth > 0 and wide_j[j]) or wide_r[di[depth]]):
            continue
        left = mmax - depth - 1
        jc = 0 if depth == 0 else cost[j]
        vv = vs[depth] + d - 5 - jc
        if vv + gain[left] < vmin:
            continue
        pp = ps[depth] + d
        if pp > target:
            continue
        rest = target - pp                             # 1-cycles still to lay, in rows of at most 6
        more = (rest + 5) // 6
        if more > left or target - 5 * (depth + 1 + more) - (cs[depth] + jc) < vmin:
            continue
        ee, ok, xx = (start if depth == 0 else jt[j, xs[depth]]), True, 0
        for q in range(d):
            c = cyc[ee]
            if seen[c] or (comp[c] >= 0 and hit[comp[c]] > 0):
                ok = False
                break
            seen[c] = 1
            if comp[c] >= 0:
                hit[comp[c]] += 1
            laid[depth, nl[depth]] = c
            nl[depth] += 1
            xx = w1i[ee]
            if q < d - 1:
                ee = w2[xx]
        if not ok:
            continue
        nodes += 1
        if nodes > cap:
            return n, nodes, over, True
        jsel[depth], dsel[depth] = j, d
        if rest == 0:
            if vv >= vmin:
                if n < out.shape[0]:
                    out[n, 0], out[n, 1] = depth + 1, vv
                    for i in range(depth + 1):
                        out[n, 2 + 2 * i], out[n, 3 + 2 * i] = jsel[i], dsel[i]
                    n += 1
                else:
                    over = True
            continue
        if left:
            depth += 1
            xs[depth], vs[depth], ps[depth], cs[depth] = xx, vv, pp, cs[depth - 1] + jc
            ji[depth], di[depth], nl[depth] = 0, -1, 0
    return n, nodes, over, False


@njit(cache=True)
def _through_cut(joins, rows, mmax, vmin, gain, jt, cost, cyc, w1i, w2, comp, ncomp, members, target, cap, out,
                 segc, segl, cseg, ncseg, start):
    """_through with a look-ahead: a 1-cycle outside F's loops that is not yet on the path must still lie in some
    possible row (a run of 3 to 6 consecutive 1-cycles of one 2-cycle that are all free: off the path, and either
    outside F's loops or in a group with no 1-cycle on the path yet).  segc[s, :segl[s]] are the 1-cycles of
    possible row s, cseg[c, :ncseg[c]] the possible rows through c."""
    nj, nr = len(joins), len(rows)
    nc = comp.shape[0]
    ns = segc.shape[0]
    seen = np.zeros(nc, np.uint8)
    hit = np.zeros(max(ncomp, 1), np.int32)
    gone = np.zeros(nc, np.uint8)                      # 1-cycle no longer free
    dead = np.zeros(ns, np.int32)                      # 1-cycles of the row that are no longer free
    cnt = np.zeros(nc, np.int32)
    for s in range(ns):
        for i in range(segl[s]):
            cnt[segc[s, i]] += 1
    zeros = 0
    for c in range(nc):
        if comp[c] < 0 and cnt[c] == 0:
            zeros += 1
    xs = np.zeros(mmax + 1, np.int32)
    vs = np.zeros(mmax + 1, np.int32)
    ps = np.zeros(mmax + 1, np.int32)
    cs = np.zeros(mmax + 1, np.int32)
    ji = np.zeros(mmax + 1, np.int32)
    di = np.zeros(mmax + 1, np.int32)
    nl = np.zeros(mmax + 1, np.int32)
    laid = np.zeros((mmax + 1, 6), np.int32)
    ng = np.zeros(mmax + 1, np.int32)                  # 1-cycles made not free at this level
    gl = np.zeros((mmax + 1, 6 + members.shape[1] * 6), np.int32)
    jsel = np.zeros(mmax + 1, np.int32)
    dsel = np.zeros(mmax + 1, np.int32)
    depth, n, nodes, over = 0, 0, 0, False
    xs[0], vs[0], ps[0], cs[0], ji[0], di[0] = 0, 0, 0, 0, 0, -1
    while depth >= 0:
        for k in range(ng[depth] - 1, -1, -1):         # give the 1-cycles of this level back
            u = gl[depth, k]
            gone[u] = 0
            for i in range(ncseg[u]):
                s = cseg[u, i]
                dead[s] -= 1
                if dead[s] == 0:
                    for t in range(segl[s]):
                        v = segc[s, t]
                        cnt[v] += 1
                        if cnt[v] == 1 and comp[v] < 0 and seen[v] == 0:
                            zeros -= 1
        ng[depth] = 0
        for i in range(nl[depth]):
            c = laid[depth, i]
            seen[c] = 0
            if comp[c] >= 0:
                hit[comp[c]] -= 1
        nl[depth] = 0
        di[depth] += 1
        if di[depth] == nr:
            di[depth] = 0
            ji[depth] += 1
        if ji[depth] >= (1 if depth == 0 else nj):
            depth -= 1
            continue
        j, d = joins[ji[depth]], rows[di[depth]]
        left = mmax - depth - 1
        jc = 0 if depth == 0 else cost[j]
        vv = vs[depth] + d - 5 - jc
        if vv + gain[left] < vmin:
            continue
        pp = ps[depth] + d
        if pp > target:
            continue
        rest = target - pp
        more = (rest + 5) // 6
        if more > left or target - 5 * (depth + 1 + more) - (cs[depth] + jc) < vmin:
            continue
        ee, ok, xx = (start if depth == 0 else jt[j, xs[depth]]), True, 0
        for q in range(d):
            c = cyc[ee]
            if seen[c] or (comp[c] >= 0 and hit[comp[c]] > 0):
                ok = False
                break
            seen[c] = 1
            if comp[c] >= 0:
                hit[comp[c]] += 1
            laid[depth, nl[depth]] = c
            nl[depth] += 1
            xx = w1i[ee]
            if q < d - 1:
                ee = w2[xx]
        if not ok:
            continue
        for i in range(nl[depth]):                     # the row and the rest of its groups are no longer free
            c = laid[depth, i]
            todo_k = -1 if comp[c] < 0 else comp[c]
            for w in range(1 if todo_k < 0 else members.shape[1] + 1):
                u = c if w == 0 else (members[todo_k, w - 1] if todo_k >= 0 else -1)
                if u < 0 or gone[u]:
                    continue
                gone[u] = 1
                gl[depth, ng[depth]] = u
                ng[depth] += 1
                for a in range(ncseg[u]):
                    s = cseg[u, a]
                    dead[s] += 1
                    if dead[s] == 1:
                        for t in range(segl[s]):
                            v = segc[s, t]
                            cnt[v] -= 1
                            if cnt[v] == 0 and comp[v] < 0 and seen[v] == 0:
                                zeros += 1
        nodes += 1
        if nodes > cap:
            return n, nodes, over, True
        if zeros > 0:
            continue
        jsel[depth], dsel[depth] = j, d
        if rest == 0:
            if vv >= vmin:
                if n < out.shape[0]:
                    out[n, 0], out[n, 1] = depth + 1, vv
                    for i in range(depth + 1):
                        out[n, 2 + 2 * i], out[n, 3 + 2 * i] = jsel[i], dsel[i]
                    n += 1
                else:
                    over = True
            continue
        if left:
            depth += 1
            xs[depth], vs[depth], ps[depth], cs[depth] = xx, vv, pp, cs[depth - 1] + jc
            ji[depth], di[depth], nl[depth], ng[depth] = 0, -1, 0, 0
    return n, nodes, over, False


def possible_rows(cyc, w1i, w2, comp, rows):
    """Every run of d consecutive 1-cycles of one 2-cycle (d in rows) that does not cross two 1-cycles of one
    group: (segc, segl, cseg, ncseg) for _through_cut."""
    segs = set()
    for e in range(len(cyc)):
        for d in rows:
            ee, cl = e, []
            for q in range(d):
                cl.append(int(cyc[ee]))
                xx = w1i[ee]
                if q < d - 1:
                    ee = w2[xx]
            g = [comp[c] for c in cl if comp[c] >= 0]
            if len(set(cl)) == d and len(g) == len(set(g)):
                segs.add(tuple(cl))
    segs = sorted(segs)
    segc = np.full((len(segs), 6), -1, np.int32)
    segl = np.array([len(x) for x in segs], np.int32)
    for i, x in enumerate(segs):
        segc[i, :len(x)] = x
    by = [[] for _ in range(len(comp))]
    for i, x in enumerate(segs):
        for c in x:
            by[c].append(i)
    width = max(len(b) for b in by)
    cseg = np.full((len(comp), width), -1, np.int32)
    ncseg = np.array([len(b) for b in by], np.int32)
    for c, b in enumerate(by):
        cseg[c, :len(b)] = b
    return segc, segl, cseg, ncseg


def groups_of(loops):
    """comp array (-1 outside the loops' 1-cycles, else the group) and the number of groups."""
    from superperm.kernel import tables as ktables
    tc = np.asarray(ktables(N).tc_cycles, np.int64)
    uf = {}

    def find(x):
        while uf[x] != x:
            uf[x] = uf[uf[x]]
            x = uf[x]
        return x
    for q in loops:
        members = [int(c) for c in tc[q]]
        for c in members:
            uf.setdefault(c, c)
        for c in members[1:]:
            a, b = find(members[0]), find(c)
            if a != b:
                uf[b] = a
    comp = np.full(tc.max() + 1, -1, np.int32)
    roots = {}
    for c in uf:
        comp[c] = roots.setdefault(find(c), len(roots))
    return comp, len(roots)


def window_need(route, ends):
    """The least TAIL with which the window of the first `ends` rows holds this main path: its rows of 5 and its
    joins other than 321 and 4321 must each come in the first `ends` rows or when at most TAIL 1-cycles are left."""
    rows = parse(route)
    total, laid, need = sum(d for d, _ in rows), 0, 0
    for k, (d, _) in enumerate(rows):
        into = rows[k - 1][1] if k > 0 else "321"
        if k >= ends and (d == 5 or into not in ("321", "4321")):
            need = max(need, total - laid)
        laid += d
    return need


def search(loops, joins, rows, vmin=15, cap=2e8, room=10_000, cut=False, ends=1000, tail=1000, start=0):
    """Every main path from permutation `start` through what the loops leave, of value vmin or more."""
    names, ji, jt, cost, cyc, w1i, w2, through = tables(joins)
    comp, ncomp = groups_of(loops)
    target = int((comp < 0).sum()) + ncomp
    mmax = (target - vmin) // 5
    gain = np.array(gains(joins, rows, mmax), np.int32)
    out = np.zeros((room, 2 + 2 * mmax), np.int16)
    rw = np.array(sorted(rows, reverse=True), np.int32)
    if cut:
        width = max(int((comp == k).sum()) for k in range(ncomp)) if ncomp else 1
        members = np.full((max(ncomp, 1), width), -1, np.int32)
        for k in range(ncomp):
            m = np.flatnonzero(comp == k)
            members[k, :len(m)] = m
        segc, segl, cseg, ncseg = possible_rows(cyc, w1i, w2, comp, rows)
        n, nodes, over, capped = _through_cut(ji, rw, mmax, vmin, gain, jt, cost, cyc, w1i, w2, comp, ncomp, members,
                                              target, int(cap), out, segc, segl, cseg, ncseg, int(start))
    else:
        wide_j = np.array([nm not in ("321", "4321") for nm in names], np.bool_)
        wide_r = np.array([d not in (6, 4, 3) for d in rw], np.bool_)
        n, nodes, over, capped = _through(ji, rw, mmax, vmin, gain, jt, cost, cyc, w1i, w2, comp, ncomp, target,
                                          int(cap), out, wide_j, wide_r, ends, tail, int(start))
    found = []
    for i in range(n):
        m = int(out[i, 0])
        text = "".join((tag(names[int(out[i, 2 + 2 * a])]) if a else "") + str(int(out[i, 3 + 2 * a]))
                       for a in range(m))
        w = build_string(text, sorted(loops), N, int(start))
        ok = bool(w) and is_superpermutation(w, N)
        found.append(dict(route=text, rows=m, value=int(out[i, 1]), length=len(w) if ok else None, ok=ok,
                          string=w if ok else None))
    return dict(groups=ncomp, target=target, steps=int(nodes), capped=bool(capped), overflow=bool(over), found=found)



def every_start(loops, joins, rows, vmin=15, cap=2e8, ends=1000, tail=1000, starts=None):
    """search() from every permutation (or each of `starts`). -> (total steps, [(start, result)] for every start
    that found a main path or hit the cap)."""
    total, hits = 0, []
    for p in (range(5040) if starts is None else starts):
        r = search(loops, joins, rows, vmin, cap, ends=ends, tail=tail, start=int(p))
        total += r["steps"]
        if r["found"] or r["capped"] or r["overflow"]:
            hits.append((int(p), r))
    return total, hits

if __name__ == "__main__":
    inp, outp = sys.argv[1], sys.argv[2]
    joins = join_codes(sys.argv[3] if len(sys.argv) > 3 else "321,312,231,132,213,4321")
    rows = [int(c) for c in (sys.argv[4] if len(sys.argv) > 4 else "6543")]
    vmin = int(sys.argv[5]) if len(sys.argv) > 5 else 15
    cap = float(sys.argv[6]) if len(sys.argv) > 6 else 2e8
    ends = int(sys.argv[7]) if len(sys.argv) > 7 else 1000       # the wider make's extras only in the first ENDS rows
    tail = int(sys.argv[8]) if len(sys.argv) > 8 else 1000       # ... or once at most TAIL 1-cycles are left
    with open(outp, "w") as fh:
        for r in map(json.loads, open(inp)):
            for k, loops in enumerate(r["finishes"]):
                t0 = time.time()
                res = search(loops, joins, rows, vmin, cap, ends=ends, tail=tail)
                line = dict(route=r["route"], finish=k, loops=sorted(loops), seconds=round(time.time() - t0, 1), **res)
                fh.write(json.dumps(line) + "\n")
                fh.flush()
                print(r["route"][:40], k, res["groups"], res["target"], res["steps"], res["capped"],
                      [(f["route"] == r["route"], f["length"]) for f in res["found"]], flush=True)
