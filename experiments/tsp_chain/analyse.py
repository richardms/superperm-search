"""Analyse solver strings: own check, step lengths, how the rotation classes are visited, decode attempt.
usage: analyse.py N FILE..."""
import collections
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
n = int(sys.argv[1])
syms = "1234567"[:n]

def analyse(w):
    N = math.factorial(n)
    idx = [i for i in range(len(w) - n + 1) if len(set(w[i:i + n])) == n]
    P = [w[i:i + n] for i in idx]
    ok = len(set(P)) == N and set(w) <= set(syms)
    rep = len(P) - len(set(P))
    steps = collections.Counter(b - a for a, b in zip(idx, idx[1:]))
    # runs of 1-letter steps = visits to rotation classes
    def cls(p):
        i = p.index("1"); return p[i:] + p[:i]
    runs = []; cur = [P[0]]
    for (a, b), p in zip(zip(idx, idx[1:]), P[1:]):
        if b - a == 1: cur.append(p)
        else: runs.append(cur); cur = [p]
    runs.append(cur)
    runlen = collections.Counter(len(r) for r in runs)
    visits = collections.Counter(cls(r[0]) for r in runs)
    whole = sum(1 for r in runs if len(r) == n)
    vis = collections.Counter(visits.values())
    return dict(length=len(w), ok=ok, repeats=rep, steps=dict(sorted(steps.items())), runs=len(runs), whole_classes=whole,
                run_lengths=dict(sorted(runlen.items())), visits_per_class=dict(sorted(vis.items())))

for fn in sys.argv[2:]:
    w = open(fn).read().strip()
    a = analyse(w)
    print(fn.split("/")[-1], a)
    try:
        from superperm.corpus import decode
        from superperm.evaluator import is_superpermutation
        d = decode(w, n)
        print("   repo check:", is_superpermutation(w, n), "| decode as kernel plus loops:", None if d is None else (d[0], len(d[1])))
    except Exception as e:
        print("   decode failed:", type(e).__name__, str(e)[:100])
