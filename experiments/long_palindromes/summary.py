"""Table of a finished list: how many main paths were listed, pass the first test, and how the finisher answered.

    python experiments/long_palindromes/summary.py DECIDED.jsonl COUNTS.json [COUNTS.json ...]
"""
from __future__ import annotations

import collections
import json
import sys


def table(decided, counts, bands=((0, 55), (56, 70), (71, 75))):
    listed, passing = collections.Counter(), collections.Counter()
    band = lambda rows: next((b for b in bands if b[0] <= rows <= b[1]), (bands[-1][1] + 1, 999))  # noqa: E731
    for f in counts:
        for rows, value, a, b in json.load(open(f))["counts"]:
            listed[band(rows), value] += a
            passing[band(rows), value] += b
    best = {}
    for f in decided:
        for line in open(f):
            r = json.loads(line)
            if r["route"] not in best or best[r["route"]]["result"] == "open":
                best[r["route"]] = r
    answer = collections.Counter((band(r["rows"]), r["value"], r["result"]) for r in best.values())
    out = []
    for key in sorted(listed):
        out.append({"rows": list(key[0]), "value": key[1], "listed": listed[key], "pass_first_test": passing[key],
                    **{k: answer[key[0], key[1], k] for k in ("dead", "works", "open")}})
    works = [r for r in best.values() if r["result"] == "works"]
    return out, works, [r for r in best.values() if r["result"] == "open"]


if __name__ == "__main__":
    rows, works, still = table([sys.argv[1]], sys.argv[2:])
    print("| rows | value | listed | pass the first test | dead | can be finished | not decided |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    for r in rows:
        print(f"| {r['rows'][0]} to {r['rows'][1]} | {r['value']} | {r['listed']:,} | {r['pass_first_test']:,} | "
              f"{r['dead']:,} | {r['works']} | {r['open']} |")
    for r in works:
        print("works:", r["value"], r["rows"], r["route"], r.get("length"))
    print("not decided:", len(still), sorted(collections.Counter(r["rows"] for r in still).items()))
