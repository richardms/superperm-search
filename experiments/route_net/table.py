"""Summarise evaluate.py results.  usage: table.py FILE..."""
import collections
import json
import sys

import numpy as np

M = ("random", "habit", "net")
rows = [json.loads(line) for f in sys.argv[1:] for line in open(f)]
G = collections.defaultdict(list)
for r in rows:
    G[r["open_end"], r["level"]].append(r)
    G[r["open_end"], "all"].append(r)
top = lambda r, m, k: "works" in r[m]["verdicts"][:k]
print("% of gaps: any legal fill found | first fill works | one of first ten works | original among all found   (random / habit / net)")
for k in sorted(G, key=str):
    z = G[k]
    c = lambda f: " / ".join(f"{100 * np.mean([f(r, m) for r in z]):.0f}" for m in M)
    print("open " if k[0] else "fixed", "level", k[1], "n", len(z), "|", c(lambda r, m: r[m]["finished"] > 0), "|", c(lambda r, m: top(r, m, 1)), "|",
          c(lambda r, m: top(r, m, 10)), "|", c(lambda r, m: r[m]["original"] >= 0), "| net only", sum(top(r, "net", 10) and not top(r, "habit", 10) for r in z),
          "habit only", sum(top(r, "habit", 10) and not top(r, "net", 10) for r in z), "| undecided", sum(r[m]["verdicts"].count("open") for r in z for m in M))
