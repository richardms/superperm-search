"""Closed chains of rows at n = 7 that a relabelling maps to themselves, for any set of joins (issue 48).

A unit of rows is followed from a fixed permutation.  If the relabelling s that takes its first permutation
to the first permutation of the next copy has order k, and the k copies never meet a 1-cycle twice, the
unit repeated k times is a closed chain that s maps to itself.  Its value is V = 1-cycles - 5 * (rows +
letters of joins beyond three), and finished with whole 2-cycles it gives a closed tour of
5904 - V / 5 letters.  A chain is kept if the 1-cycles it leaves are a multiple of 5, since otherwise
nothing finishes it.  A finish that s also maps to itself needs more: the number of 2-cycles,
(720 - 1-cycles) / 5, must be a multiple of k.  That always holds for k = 2, 3, 4, 6 and 12.  For k = 5
it holds only if the unit's value leaves 4 on division by 5, for k = 10 only if it leaves 2.  Chains
that fail only that are kept, because a finish without the symmetry could still exist: five-fold chains
of value 10, 15 or 25 and ten-fold chains of value 10.  To list them, give VMIN_UNIT 2 or 1.

Joins are written as in superperm/routes.py: 321 is the ordinary join, 4321 the ordinary four-letter one.
"all3" is the five joins of three letters, "all4" these and the 23 joins of four letters.

usage: chains.py JOINS MMAX VMIN_UNIT VMIN TMAX SHARD NSHARDS OUT.npz [KLIST]
  MMAX       longest unit, in rows
  VMIN_UNIT  least value of a unit (the search is cut with it)
  VMIN       least value of the closed chain
  TMAX       most joins per unit that are not 321 or 4321
  KLIST      keep only these orders, e.g. 5,10 (default: all)
"""
from __future__ import annotations

import itertools
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm.kernel import tables  # noqa: E402
from superperm.routes import _perm, join_table, unparse  # noqa: E402

N, W = 7, 12          # 720 one-cycles = 12 words of 64 bits
ORDINARY = ("321", "4321")


def join_codes(spec: str) -> list[str]:
    three = ["321", "312", "231", "132", "213"]
    if spec == "all3":
        return three
    if spec == "all4":
        four = ["".join(c) for c in itertools.permutations("1234") if "".join(c) != "1234"]
        return three + ["4321", "4312"] + [c for c in four if c not in ("4321", "4312")]
    return spec.split(",")


def build(codes: list[str]):
    """pm[e, d]: the 1-cycles of a row of d entered at permutation e, as a bit mask; px[e, d]: the permutation
    the row ends on; jt[j, x]: where join j leads from x; pen[j]: its letters beyond three;
    order[p]: order of the relabelling that takes permutation 0 to p."""
    t = tables(N)
    P = t.n_perms
    pm = np.zeros((P, N, W), np.uint64)
    px = np.zeros((P, N), np.int32)
    mask = np.zeros((P, W), np.uint64)
    cur = np.arange(P)
    for d in range(1, N):
        ring = t.cyc[cur]
        mask[np.arange(P), ring // 64] |= np.uint64(1) << (ring % 64).astype(np.uint64)
        x = t.w1_inv[cur]
        pm[:, d] = mask
        px[:, d] = x
        cur = t.w2[x]
    assert sorted(codes, key=len) == list(codes), "joins of three letters first"
    jt = np.stack([join_table(N, c) for c in codes]).astype(np.int32)
    pen = np.array([len(c) - 3 for c in codes], np.int64)
    special = np.array([c not in ORDINARY for c in codes], np.int64)
    perms = _perm(N)[0]
    lo = int(perms.min())
    order = np.zeros(P, np.int32)
    for i, p in enumerate(perms - lo):
        x, o = p, 1
        while (x != np.arange(N)).any():
            x, o = p[x], o + 1
        order[i] = o
    return pm, px, jt, pen, special, order


def loop_tables():
    """For the first test: 1-cycle, last-permutation and 2-cycle tables, and the seven 2-cycles through each 1-cycle."""
    t = tables(N)
    through = [[] for _ in range(t.n_cycles)]
    for q, members in enumerate(t.tc_cycles):
        for c in members:
            through[int(c)].append(q)
    return (t.cyc.astype(np.int32), t.w1_inv.astype(np.int32), t.w2.astype(np.int32), t.tc.astype(np.int32),
            t.tc_cycles.astype(np.int32), np.array(through, np.int32))


@njit(cache=True)
def no_loop_for_some_cycle(dig, jnt, m, k, jt, cyc, w1_inv, w2, tc, tc_cycles, through):
    """True if some 1-cycle off the closed chain lies in no whole 2-cycle that could be added: then no set of
    whole 2-cycles finishes the chain, with or without symmetry.  A 2-cycle can be added if it has at most
    one 1-cycle on the chain and the chain does not itself leave a 1-cycle along it."""
    on = np.zeros(through.shape[0], np.bool_)
    barred = np.zeros(tc_cycles.shape[0], np.bool_)
    e = 0
    for i in range(k * m):
        r = i % m
        cur = e
        x = cur
        for q in range(dig[r]):
            on[cyc[cur]] = True
            x = w1_inv[cur]
            barred[tc[x]] = True
            cur = w2[x]
        e = jt[jnt[r], x]
    for q in range(tc_cycles.shape[0]):
        if not barred[q]:
            hits = 0
            for i in range(tc_cycles.shape[1]):
                if on[tc_cycles[q, i]]:
                    hits += 1
            if hits > 1:
                barred[q] = True
    for c in range(through.shape[0]):
        if not on[c]:
            alive = False
            for i in range(through.shape[1]):
                if not barred[through[c, i]]:
                    alive = True
                    break
            if not alive:
                return True
    return False


@njit(cache=True)
def first_test(o_dig, o_jnt, o_len, o_k, jt, cyc, w1_inv, w2, tc, tc_cycles, through):
    out = np.zeros(o_len.shape[0], np.bool_)
    for i in range(o_len.shape[0]):
        out[i] = not no_loop_for_some_cycle(o_dig[i], o_jnt[i], o_len[i], o_k[i], jt, cyc, w1_inv, w2, tc, tc_cycles, through)
    return out


@njit(cache=True)
def walk(dig, jnt, m, rows, pm, px, jt):
    """Rows of the repeated unit that fit before a 1-cycle would repeat (at most `rows`)."""
    vis = np.zeros(W, np.uint64)
    e = 0
    for i in range(rows):
        r = i % m
        d = dig[r]
        for w in range(W):
            if pm[e, d, w] & vis[w]:
                return i
        for w in range(W):
            vis[w] |= pm[e, d, w]
        e = jt[jnt[r], px[e, d]]
    return rows


@njit(cache=True)
def scan(mmax, vmin, Vmin, tmax, shard, nshards, maxrows, budget, kmask, pm, px, jt, pen, special, order,
         o_dig, o_jnt, o_len, o_val, o_k, per_depth):
    J = jt.shape[0]
    NC = 6 * J
    SD = 9
    choice = np.full(mmax, -1, np.int64)
    entry = np.zeros(mmax + 1, np.int32)
    val = np.zeros(mmax + 1, np.int64)
    nsp = np.zeros(mmax + 1, np.int64)
    rings = np.zeros(mmax + 1, np.int64)
    vis = np.zeros((mmax + 1, W), np.uint64)
    D = np.zeros(mmax, np.int8)
    Jn = np.zeros(mmax, np.int8)
    cnt = 0
    depth = 0
    nodes = 0
    # A row adds at most 1 to the value, so every closed chain has a turn at which all sums of its first
    # rows are at least min(value, 1) (start after the last lowest point).  Only such units are followed.
    vfloor = min(vmin, 1)
    while depth >= 0:
        choice[depth] += 1
        c = choice[depth]
        if c >= NC:
            choice[depth] = -1
            depth -= 1
            continue
        d = 6 - c // J
        j = c % J
        e = entry[depth]
        if j == 0:
            hit = False
            for w in range(W):
                if pm[e, d, w] & vis[depth, w]:
                    hit = True
                    break
            if hit:
                choice[depth] += J - 1
                continue
        v = val[depth] + d - 5 - 5 * pen[j]
        rest = mmax - depth - 1
        if v + rest < vmin or v < vfloor:
            if pen[j] > 0:                      # the joins of four letters come last and all fail alike
                choice[depth] += J - 1 - j
            continue
        ns = nsp[depth] + special[j]
        if ns > tmax:
            continue
        if depth == SD - 1 and nshards > 1:
            h = 0
            for i in range(SD):
                h = (h * 1000003 + choice[i] + 7) % 2147483647
            if h % nshards != shard:
                continue
        nodes += 1
        per_depth[depth] += 1
        if nodes > budget:
            return cnt, -nodes
        D[depth] = d
        Jn[depth] = j
        en = jt[j, px[e, d]]
        m = depth + 1
        if v >= vmin and (m >= SD or shard == 0):
            k = order[en]
            mr = rings[depth] + d
            if k >= 2 and (kmask >> k) & 1 and k * v >= Vmin and k * m <= maxrows and k * mr <= 720 \
                    and (720 - k * mr) % 5 == 0:
                if walk(D, Jn, m, k * m, pm, px, jt) == k * m:
                    if cnt < o_len.shape[0]:
                        for i in range(m):
                            o_dig[cnt, i] = D[i]
                            o_jnt[cnt, i] = Jn[i]
                        o_len[cnt] = m
                        o_val[cnt] = v
                        o_k[cnt] = k
                    cnt += 1
        if rest > 0:
            for w in range(W):
                vis[depth + 1, w] = vis[depth, w] | pm[e, d, w]
            entry[depth + 1] = en
            val[depth + 1] = v
            nsp[depth + 1] = ns
            rings[depth + 1] = rings[depth] + d
            depth += 1
    return cnt, nodes


def unit_text(dig, jnt, codes) -> str:
    """Route text of a unit.  Copies can be put side by side: a join that is not written is the ordinary one."""
    return unparse([(int(d), codes[int(j)]) for d, j in zip(dig, jnt)])


def enumerate_units(spec, mmax, vmin, Vmin, tmax, shard=0, nshards=1, klist=None, budget=1 << 62, cap=4_000_000,
                    maxrows=150):
    codes = join_codes(spec)
    pm, px, jt, pen, special, order = build(codes)
    kmask = sum(1 << k for k in (klist or range(2, 13)))
    o_dig = np.zeros((cap, mmax), np.int8)
    o_jnt = np.zeros((cap, mmax), np.int8)
    o_len = np.zeros(cap, np.int16)
    o_val = np.zeros(cap, np.int16)
    o_k = np.zeros(cap, np.int16)
    per_depth = np.zeros(mmax, np.int64)
    cnt, nodes = scan(mmax, vmin, Vmin, tmax, shard, nshards, maxrows, budget, kmask, pm, px, jt, pen, special,
                      order, o_dig, o_jnt, o_len, o_val, o_k, per_depth)
    kept = min(cnt, cap)
    alive = first_test(o_dig[:kept], o_jnt[:kept], o_len[:kept], o_k[:kept], jt, *loop_tables())
    return dict(codes=codes, dig=o_dig[:kept], jnt=o_jnt[:kept], len=o_len[:kept], val=o_val[:kept], k=o_k[:kept],
                alive=alive, found=cnt, nodes=nodes, per_depth=per_depth)


def canonical(dig, jnt, m):
    """Least rotation of a unit, so that each closed chain is counted once."""
    seq = [(int(dig[i]), int(jnt[i])) for i in range(m)]
    return min(tuple(seq[i:] + seq[:i]) for i in range(m))


if __name__ == "__main__":
    spec = sys.argv[1]
    mmax, vmin, Vmin, tmax, shard, nshards = map(int, sys.argv[2:8])
    out = sys.argv[8]
    klist = [int(x) for x in sys.argv[9].split(",")] if len(sys.argv) > 9 else None
    t0 = time.time()
    r = enumerate_units(spec, mmax, vmin, Vmin, tmax, shard, nshards, klist)
    print("joins", ",".join(r["codes"]), "found", r["found"], "nodes", r["nodes"], "per depth", r["per_depth"].tolist(),
          round(time.time() - t0, 1), "s", flush=True)
    print("pass the first test:", int(r["alive"].sum()), "of", len(r["alive"]), flush=True)
    np.savez_compressed(out, codes=np.array(r["codes"]), dig=r["dig"], jnt=r["jnt"], len=r["len"], val=r["val"], k=r["k"],
                        alive=r["alive"], found=r["found"], nodes=r["nodes"])
