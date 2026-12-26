"""Harvest analysis: distinct strings up to relabelling and reversal, how far each is from the start, decode.
usage: hv_an.py START_FILE HARVEST_FILE [MAXLEN [OUT_DISTINCT]]   (decodes at most 40 strings per length)"""
import collections
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm.corpus import canonical, decode
from superperm.evaluator import is_superpermutation
start = "".join(c for c in open(sys.argv[1]).read() if c in "1234567")
maxlen = int(sys.argv[3]) if len(sys.argv) > 3 else 10**9
def edges(w, n=7):
    idx = [i for i in range(len(w) - n + 1) if len(set(w[i:i + n])) == n]
    P = [w[i:i + n] for i in idx]
    return set(zip(P, P[1:])), collections.Counter(b - a for a, b in zip(idx, idx[1:]))
E0, _ = edges(start)
c0 = canonical(start)
seen = {}; rows = []; ndec = collections.Counter()
out = open(sys.argv[4], 'w') if len(sys.argv) > 4 else None
for l in open(sys.argv[2]):
    L, w = l.split(); L = int(L)
    if L > maxlen: continue
    assert len(w) == L and is_superpermutation(w, 7)
    c = canonical(w)
    if c in seen: continue
    seen[c] = 1
    E, st = edges(w)
    ndec[L] += 1
    d = decode(w) if ndec[L] <= 40 else None
    rows.append((L, len(E0 - E), dict(sorted(st.items())), None if d is None else d[0], c == c0))
    if out: out.write(f"{L} {len(E0 - E)} {w}\n")
bylen = collections.Counter(r[0] for r in rows)
print("distinct up to relabelling and reversal:", dict(sorted(bylen.items())))
for L in sorted(bylen):
    rs = [r for r in rows if r[0] == L]
    kern = collections.Counter(r[3] for r in rs)
    dist = [r[1] for r in rs]
    import statistics
    print(L, "n", len(rs), "edges of the start not kept: min", min(dist), "median", statistics.median(dist), "max", max(dist), "| is start:", sum(r[4] for r in rs), "| kernels:", len(kern), "decodable", sum(v for k, v in kern.items() if k), "| step counts of first:", rs[0][2])
    for k, v in kern.most_common(4): print("     ", v, k)
