"""Glue main paths of two families as words of rows (issue 273).

A main path is a word of rows (a row of d 1-cycles of one 2-cycle) and joins.  The word is relative: laid from any
permutation it gives a main path.  So the first i rows of a word A, a join c, and the rows of a word B from row j on
make a word again; it is a main path if it lays without meeting a 1-cycle twice.  Its value is that of its rows and
joins (a row of d 1-cycles is worth d - 5, a join of four letters -5): 15, 10 or 5 means a string of 5,905, 5,906 or
5,907 once loops finish it (the exact loop solver `settle` decides, see judge.py).

    python glue.py A.txt B.txt CODES MINVALUE OUT.jsonl [LEAST [MAXVALUE]]

A.txt, B.txt: one route per line (both readings of each are used).  CODES: all3 or all4, the joins tried as glue.
Writes one line per glued main path that lays and is worth from MINVALUE to MAXVALUE, a multiple of 5 (loops can
finish no other), with at least LEAST rows from each word: a, b (line numbers), ra, rb (0 forwards, 1 read
backwards), i (rows kept from A), j (first row taken from B), join, value, route.  The same main path can come from
many cuts; judge.py takes each once.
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
sys.path.insert(0, str(ROOT / 'experiments' / 'sym_chains'))
from superperm.kernel import tables  # noqa: E402
from superperm.routes import join_table, mirror, parse, unparse  # noqa: E402
from chains import join_codes  # noqa: E402

N = 7
T = tables(N)
CYC = np.asarray(T.cyc, np.int32)
W1I = np.asarray(T.w1_inv, np.int32)
W2 = np.asarray(T.w2, np.int32)


def code_list(spec):
    codes = list(join_codes(spec))
    if '321' in codes:
        codes.remove('321')
    return ['321'] + codes


def encode(text, index):
    rows = parse(text)
    d = np.array([r[0] for r in rows], np.int32)
    j = np.array([index[r[1]] if r[1] else -1 for r in rows], np.int32)
    return d, j


@njit(cache=True)
def lay_prefix(d, j, i, start, cyc, w1i, w2, jt, seen):
    """Lay rows 0..i-1 from `start` (the join after row i-1 is not taken); mark seen; -> exit or -1."""
    e = start
    x = -1
    for r in range(i):
        for q in range(d[r]):
            c = cyc[e]
            if seen[c]:
                return -1
            seen[c] = True
            x = w1i[e]
            if q < d[r] - 1:
                e = w2[x]
        if r < i - 1:
            e = jt[j[r], x]
    return x


@njit(cache=True)
def lay_suffix(d, j, k, entry, cyc, w1i, w2, jt, seen, mark, stamp):
    """Lay rows k.. from `entry` against `seen` (and this call's own 1-cycles, marked with `stamp`); -> True if
    no 1-cycle is met twice."""
    e = entry
    n = len(d)
    for r in range(k, n):
        for q in range(d[r]):
            c = cyc[e]
            if seen[c] or mark[c] == stamp:
                return False
            mark[c] = stamp
            x = w1i[e]
            if q < d[r] - 1:
                e = w2[x]
        if r < n - 1:
            e = jt[j[r], x]
    return True


@njit(cache=True)
def scan(entry, seen, vg, minv, Bd, Bj, off, lens, suf, sufoff, cyc, w1i, w2, jt, mark, stamp0, out):
    """Every (word, k) of the flattened B words whose rows k.. lay from `entry` against `seen` with total value
    vg + suffix >= minv.  -> (number written to out, next stamp)."""
    m = 0
    stamp = stamp0
    for w in range(len(off)):
        o, n = off[w], lens[w]
        for k in range(1, n):
            if vg + suf[sufoff[w] + k] < minv:
                continue
            stamp += 1
            e = entry
            ok = True
            for r in range(k, n):
                for q in range(Bd[o + r]):
                    c = cyc[e]
                    if seen[c] or mark[c] == stamp:
                        ok = False
                        break
                    mark[c] = stamp
                    x = w1i[e]
                    if q < Bd[o + r] - 1:
                        e = w2[x]
                if not ok:
                    break
                if r < n - 1:
                    e = jt[Bj[o + r], x]
            if ok:
                if m < len(out):
                    out[m, 0] = w
                    out[m, 1] = k
                m += 1
    return m, stamp


def row_values(d, j, codes):
    """value of each row with the join after it (four-letter join -5)."""
    v = d - 5
    extra = np.array([(len(codes[c]) - 3) if c >= 0 else 0 for c in j], np.int32)
    return v - 5 * extra


def glue(A, B, spec, minv, least=0, maxv=10 ** 9):
    """Every glued main path of the words A (first rows) and B (last rows), as dicts (see the module text)."""
    codes = code_list(spec)
    index = {c: k for k, c in enumerate(codes)}
    for t in A + B + [mirror(x) for x in A + B]:   # every join met in a word (or its mirror image) needs a table
        for _, c in parse(t):
            if c and c not in index:
                index[c] = len(codes)
                codes.append(c)
    jt = np.stack([join_table(N, c) for c in codes]).astype(np.int32)
    glue_codes = [k for k, c in enumerate(codes) if c in set(code_list(spec))]
    words_a = [(a, ra, *encode(mirror(t) if ra else t, index)) for a, t in enumerate(A) for ra in (0, 1)]
    words_b = [(b, rb, *encode(mirror(t) if rb else t, index)) for b, t in enumerate(B) for rb in (0, 1)]
    suf = []   # value of rows k.. of each B word (with the joins after them; the last row has none)
    for b, rb, d, j in words_b:
        rv = row_values(d, j, codes)
        suf.append(np.concatenate([np.cumsum(rv[::-1])[::-1], [0]]))
    Bd = np.concatenate([d for _, _, d, _ in words_b]).astype(np.int32)
    Bj = np.concatenate([j for _, _, _, j in words_b]).astype(np.int32)
    lens = np.array([len(d) for _, _, d, _ in words_b], np.int64)
    off = np.concatenate([[0], np.cumsum(lens)[:-1]]).astype(np.int64)
    sufflat = np.concatenate(suf).astype(np.int64)
    sufoff = np.concatenate([[0], np.cumsum([len(s) for s in suf])[:-1]]).astype(np.int64)
    seen = np.zeros(T.n_cycles, np.bool_)
    mark = np.zeros(T.n_cycles, np.int64)
    buf = np.zeros((200000, 2), np.int64)
    stamp = 0
    last = {}   # the text of rows k.. of a B word, made once
    for a, ra, da, ja in words_a:
        rva = row_values(da, ja, codes)
        for i in range(1, len(da)):
            seen[:] = False
            x = lay_prefix(da, ja, i, 0, CYC, W1I, W2, jt, seen)
            if x < 0:
                continue
            va = int(rva[:i - 1].sum()) + int(da[i - 1]) - 5     # rows before i with their joins, row i-1 bare
            head = [(int(dd), codes[jj]) for dd, jj in zip(da[:i], ja[:i])]
            for g in glue_codes:
                first = None
                vg = va - 5 * (len(codes[g]) - 3)
                m, stamp = scan(int(jt[g, x]), seen, vg, minv, Bd, Bj, off, lens, sufflat, sufoff, CYC, W1I, W2, jt,
                                mark, stamp, buf)
                assert m <= len(buf)
                for w, k in buf[:m].tolist():
                    b, rb, db, jb = words_b[w]
                    v = vg + int(suf[w][k])
                    if v % 5 or v > maxv or i < least or len(db) - k < least:
                        continue
                    if first is None:
                        first = unparse(head[:-1] + [(head[-1][0], codes[g])])
                    if (w, k) not in last:
                        last[w, k] = unparse([(int(dd), codes[jj] if jj >= 0 else '') for dd, jj in zip(db[k:], jb[k:])])
                    yield dict(a=a, ra=ra, b=b, rb=rb, i=i, j=int(k), join=codes[g], value=v,
                               route=first + last[w, k])


def main():
    fa, fb, spec, minv, out = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5]
    least = int(sys.argv[6]) if len(sys.argv) > 6 else 0
    maxv = int(sys.argv[7]) if len(sys.argv) > 7 else 10 ** 9
    A = [line.split()[0] for line in open(fa) if line.strip()]
    B = [line.split()[0] for line in open(fb) if line.strip()]
    t0 = time.time()
    found = 0
    with open(out, 'w') as f:
        for r in glue(A, B, spec, minv, least, maxv):
            f.write(json.dumps(r) + '\n')
            found += 1
    print(json.dumps(dict(words_a=2 * len(A), words_b=2 * len(B), found=found, seconds=round(time.time() - t0))),
          flush=True)


if __name__ == '__main__':
    main()
