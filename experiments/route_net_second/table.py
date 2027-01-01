"""Tables from fill.py and judge.py.  usage: table.py FILLS.jsonl[.gz] [VERDICTS.json]

Without VERDICTS.json the verdicts must be in the file itself, as in data/route_net_second/*.jsonl.gz."""
import collections
import gzip
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm import routes as R  # noqa: E402

with (gzip.open if sys.argv[1].endswith(".gz") else open)(sys.argv[1], "rt") as f:
    recs = [json.loads(x) for x in f]
if len(sys.argv) > 2:
    V = {t: v["verdict"] for t, v in json.load(open(sys.argv[2])).items()}
else:
    V = {t: v for r in recs for m in r["methods"].values() for t, v in zip(m["fills"], m["verdicts"])}
names = list(recs[0]["methods"])
ok = {(r["gap"], m): [V[t] == "works" for t in r["methods"][m]["fills"]] for r in recs for m in names}
SIZE = {3: "4-7", 4: "8-15", 5: "16-31"}


def sign(a, b):
    """two-sided sign test"""
    n = a + b
    return min(1.0, 2 * sum(math.comb(n, k) for k in range(min(a, b) + 1)) / 2 ** n) if n else 1.0


def block(title, z):
    if not z:
        return
    print(f"\n{title}: {len(z)} gaps")
    print(f"  {'method':11s} {'first works':>11s} {'one of ten':>10s} {'cut rows back':>13s} {'any fill':>8s} {'ms median':>9s} {'ms mean':>8s}")
    for m in names:
        q = [r["methods"][m] for r in z]
        pc = lambda f: 100 * np.mean(f)
        print(f"  {m:11s} {pc([any(ok[r['gap'], m][:1]) for r in z]):10.0f}% {pc([any(ok[r['gap'], m]) for r in z]):9.0f}% {pc([x['original'] >= 0 for x in q]):12.0f}% "
              f"{pc([x['finished'] > 0 for x in q]):7.0f}% {np.median([x['ms'] for x in q]):9.0f} {np.mean([x['ms'] for x in q]):8.0f}")
    for a in ("net0", "net1"):
        for b in [m for m in names if m.startswith("habit") and a in names]:
            x = sum(any(ok[r["gap"], a]) and not any(ok[r["gap"], b]) for r in z)
            y = sum(any(ok[r["gap"], b]) and not any(ok[r["gap"], a]) for r in z)
            print(f"  only {a} {x}, only {b} {y}, sign test {sign(x, y):.3g}")
    for m in ("habit", "net0", "net1"):
        t = [r["truth"][m] for r in z]
        print(f"  cut rows under {m}: right row first {100 * sum(x['first'] for x in t) / sum(x['steps'] for x in t):.0f}%, log-probability per row {sum(x['log_prob'] for x in t) / sum(x['steps'] for x in t):.2f}")


G = collections.defaultdict(list)
for r in recs:
    G[r["open_end"], r["level"]].append(r)
block("4 to 15 rows, fixed and open together", [r for r in recs if r["level"] < 5])
for k in sorted(G):
    block(f"{SIZE[k[1]]} rows, {'open end' if k[0] else 'fixed'}", G[k])
print("\nverdicts of the different fills", dict(collections.Counter(V.values())))
odd = lambda r: any(j not in ("", "321", "4321") for _, j in R.parse(r["text"])[r["from"] - 1:r["to"]])  # noqa: E731
for name, z in (("only the joins 321 and 4321 cut out", [r for r in recs if not odd(r)]), ("312, 132 or 213 among the joins cut out", [r for r in recs if odd(r)])):
    for level in sorted({r["level"] for r in z}):
        q = [r for r in z if r["level"] == level and not r["open_end"]]
        if q:
            print(f"{SIZE[level]} rows fixed, {name}: {len(q)} gaps, one of ten works:", ", ".join(f"{m} {100 * np.mean([any(ok[r['gap'], m]) for r in q]):.0f}%" for m in names))
