"""Finish a main path by rule, with no search for the loops (the rule read off Egan's 5,908 string).

Rule (s, side, f): one symbol s never hops.  For a 1-cycle, look at the symbol b right after s (side +1) or
right before s (side -1): the loop that brings the 1-cycle in is the one in which the symbol f(b) hops.
For any table f with f(b) != b this splits ALL 720 1-cycles into 144 sets of five, each set being a 2-cycle
less the 1-cycle where the hopping symbol stands between s and b.  A main path fits the rule when it is a
union of such sets; the loops are then the other sets, with nothing left to choose.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import itertools

import numpy as np

from superperm.kernel import tables
from superperm.perms import all_perms
from superperm.routes import build_string, lay, perm_id

N = 7
T = tables(N)
P = all_perms(N)
NC = T.n_cycles
REP = np.zeros((NC, N), np.int64)
_seen = np.zeros(NC, bool)
for _p in range(len(P)):
    _c = int(T.cyc[_p])
    if not _seen[_c]:
        _seen[_c] = True
        REP[_c] = P[_p]
NAME2Q = {(int(x), tuple(int(v) for v in sig)): q for q, (x, sig) in enumerate(T.tc_names)}


def _cyc_of(order) -> int:
    return int(T.cyc[perm_id("".join(str(int(v) + 1) for v in order), N)])


def _canon(sig):
    i = sig.index(min(sig))
    return tuple(sig[i:] + sig[:i])


def build_tables():
    """NB[s, side][v] = neighbour of s; SET[s, side][v, x] = the five 1-cycles of the set of v if x hops (-1: none);
    LOOP[s, side][v, x] = number of that 2-cycle."""
    NB = np.zeros((N, 2, NC), np.int64)
    SET = np.full((N, 2, NC, N, N - 2), -1, np.int64)
    LOOP = np.full((N, 2, NC, N), -1, np.int64)
    q_by_sig = {}
    for q, (x, sig) in enumerate(T.tc_names):
        q_by_sig[(int(x), _canon([int(v) for v in sig]))] = q
    for v in range(NC):
        o = [int(a) for a in REP[v]]
        for s in range(N):
            i = o.index(s)
            for si, side in enumerate((1, -1)):
                b = o[(i + side) % N]
                NB[s, si, v] = b
                for x in range(N):
                    if x in (s, b):
                        continue
                    rest = [a for a in o if a != x]
                    LOOP[s, si, v, x] = q_by_sig[(x, _canon(rest))]
                    j = rest.index(s)
                    k = 0
                    for g in range(N - 1):  # x goes in after rest[g]
                        if (side == 1 and g == j) or (side == -1 and (g + 1) % (N - 1) == j):
                            continue  # between s and b: that 1-cycle is where the loop hangs
                        SET[s, si, v, x, k] = _cyc_of(rest[:g + 1] + [x] + rest[g + 1:])
                        k += 1
    return NB, SET, LOOP


_TAB = None


def tabs():
    global _TAB
    if _TAB is None:
        _TAB = build_tables()
    return _TAB


def fits(cycles):
    """Rules under which the 1-cycles of a main path are a union of sets: -> list of (s, side, {b: [x, ...]})."""
    NB, SET, LOOP = tabs()
    on = np.zeros(NC, bool)
    idx = np.array(sorted(cycles))
    on[idx] = True
    out = []
    for s in range(N):
        for si in range(2):
            whole = np.where(SET[s, si, idx] >= 0, on[SET[s, si, idx]], False).all(axis=2)  # (m, N)
            nb = NB[s, si, idx]
            table = {}
            for b in range(N):
                if b == s:
                    continue
                rows = whole[nb == b]
                xs = [x for x in range(N) if x not in (s, b) and (len(rows) == 0 or rows[:, x].all())]
                if not xs:
                    table = None
                    break
                table[b] = xs
            if table is not None:
                out.append((s, (1, -1)[si], table))
    return out


def loops_of(cycles, s, side, f):
    """The loops the rule (s, side, f) gives around a main path that fits it: sorted 2-cycle numbers."""
    NB, SET, LOOP = tabs()
    si = 0 if side == 1 else 1
    on = np.zeros(NC, bool)
    on[list(cycles)] = True
    loops = set()
    for v in np.flatnonzero(~on):
        loops.add(int(LOOP[s, si, v, f[int(NB[s, si, v])]]))
    return sorted(loops)


def rule_strings(text: str, start=0, limit: int = 100000):
    """Every checked string the rules give for this main path: -> list of (s, side, f, loops, string)."""
    k = lay(text, N, start)
    if k is None or (NC - len(k.cycles)) % (N - 2):
        return []
    out, seen = [], set()
    for s, side, table in fits(k.cycles):
        keys = sorted(table)
        for choice in itertools.islice(itertools.product(*[table[b] for b in keys]), limit):
            f = dict(zip(keys, choice))
            loops = loops_of(k.cycles, s, side, f)
            if len(loops) != (NC - len(k.cycles)) // (N - 2) or tuple(loops) in seen:
                continue
            seen.add(tuple(loops))
            st = build_string(text, loops, N, start)
            if st:
                out.append((s, side, f, loops, st))
    return out


if __name__ == "__main__":
    import time

    from superperm.evaluator import is_superpermutation

    for text in sys.argv[1:]:
        t0 = time.time()
        k = lay(text, N, 0)
        fs = fits(k.cycles)
        res = rule_strings(text)
        ok = sum(is_superpermutation(r[4], N) for r in res)
        print(text, "value", k.score, "| rules that fit:", len(fs), "| strings:", len(res), "all valid" if ok == len(res) else "INVALID",
              sorted(set(len(r[4]) for r in res)), round(time.time() - t0, 1), "s", flush=True)
