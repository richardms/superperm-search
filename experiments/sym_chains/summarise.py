"""The table of docs/symmetric_chains.md from the verdict files.
usage: summarise.py DECIDED.jsonl[.gz] [CP.jsonl] ..."""
from __future__ import annotations

import collections
import gzip
import json
import sys


def read(fn):
    with (gzip.open(fn, "rt") if fn.endswith(".gz") else open(fn)) as f:
        return [json.loads(line) for line in f]


if __name__ == "__main__":
    chains, cp = {}, {}
    for fn in sys.argv[1:]:
        for r in read(fn):
            if "first" in r:
                chains[(r["unit"], r["k"])] = r
            else:
                cp[(r["unit"], r["k"])] = r["any"] if cp.get((r["unit"], r["k"])) in (None, "open") else cp[(r["unit"], r["k"])]
    rows = collections.defaultdict(collections.Counter)
    span = collections.defaultdict(list)
    for key, r in chains.items():
        g = (r["k"], r["V"])
        span[g].append(r["rows"])
        rows[g]["chains"] += 1
        rows[g]["four"] += any(len(j) == 4 for j in r["joins"])
        rows[g]["old"] += set(r["joins"]) <= {"321", "4321"}
        if not r["first"]:
            rows[g]["first test"] += 1
        elif r["any"] == "open":
            rows[g]["cp " + cp.get(key, "not run")] += 1
        else:
            rows[g]["settle " + r["any"]] += 1
    cols = ["chains", "old", "four", "first test", "settle dead", "cp dead", "cp open", "cp not run", "settle works", "cp works"]
    print("| Order | V | Rows | " + " | ".join(cols) + " |")
    print("|---:|---:|---|" + "---:|" * len(cols))
    for g in sorted(rows):
        print(f"| {g[0]} | {g[1]} | {min(span[g])} to {max(span[g])} | " + " | ".join(str(rows[g][c]) for c in cols) + " |")
    total = collections.Counter()
    for g in rows:
        total.update(rows[g])
    print("| all | | | " + " | ".join(str(total[c]) for c in cols) + " |")
