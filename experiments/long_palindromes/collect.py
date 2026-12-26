"""Put the parts of one list together: the counts of all parts in one file and one verdict for every main path.

    python experiments/long_palindromes/collect.py NAME OUT_DIR DECIDED.jsonl[,MORE.jsonl] PART.jsonl [PART.jsonl ...]
                                                   [value=V]

Writes OUT_DIR/counts_NAME.json and OUT_DIR/verdicts_NAME.jsonl.gz (one line for every main path that passes the first
test: route, rows, value, result, tool, steps; for "works" also the loops of one finish and the length of the string;
for the closed chains of experiments/long_rings also the unit, the order of the renaming and the chain's value;
for the repeated units of experiments/powers the unit, the number of copies and the joins between them).
A main path that is "open" in one file of verdicts and decided in another keeps the decided one; of two decided
ones the first file counts.  `source` names the file of a verdict that is not from this folder's `decide.py`.
With value=V only the main paths of value V are kept (a list for value 10 and more also holds the list for 15).
"""
from __future__ import annotations

import collections
import gzip
import json
import sys
from pathlib import Path

if __name__ == "__main__":
    name, out, decided, parts = sys.argv[1], Path(sys.argv[2]), sys.argv[3].split(","), sys.argv[4:]
    only = [int(a[6:]) for a in parts if a.startswith("value=")]          # keep the main paths of this value only
    parts = [a for a in parts if not a.startswith("value=")]
    out.mkdir(parents=True, exist_ok=True)
    counts, nodes, seconds, head = collections.Counter(), 0, 0.0, None
    listed, numbers = {}, []
    for f in parts:
        c = json.load(open(f + ".counts.json"))
        key = {k: c[k] for k in ("k", "copies", "mmax", "kmax", "vmin", "joins", "rows", "connectors", "ends",
                                 "nparts") if k in c}
        assert head in (None, key), "parts of different lists"
        head = key
        numbers.append(c["part"])
        nodes += c["nodes"]
        seconds += c["seconds"]
        for rows, value, a, b in c["counts"]:
            if not only or value in only:
                counts[rows, value, 0] += a
                counts[rows, value, 1] += b
        for line in open(f):
            r = json.loads(line)
            if r["first_test"] and (not only or r["value"] in only):
                assert r["route"] not in listed
                listed[r["route"]] = r
    if sorted(numbers) != list(range(head["nparts"])):       # a part given twice can hide a missing one
        raise ValueError(f"expected each part number of {head['nparts']} exactly once, got {sorted(numbers)}")
    best = {}
    for f in decided:                                  # also files of verdicts of earlier issues (.gz)
        for line in (gzip.open(f, "rt") if f.endswith(".gz") else open(f)):
            r = json.loads(line)
            if r["route"] in listed and (r["route"] not in best or best[r["route"]]["result"] == "open"):
                if f.endswith(".gz"):
                    r = dict(r, rows=listed[r["route"]]["rows"], value=listed[r["route"]]["value"],
                             source="/".join(Path(f).parts[-2:]))
                    if r["result"] == "open" and r["route"] in best:
                        continue
                best[r["route"]] = r
    assert set(best) == set(listed), f"{len(set(listed) - set(best))} main paths without a verdict"
    table = sorted({(rows, value) for rows, value, _ in counts})
    with open(out / f"counts_{name}.json", "w") as fh:
        json.dump({**{k: v for k, v in head.items() if k != "nparts"}, **({"only_value": only[0]} if only else {}),
                   "nodes": nodes, "core_seconds": round(seconds),
                   "counts": [[rows, value, counts[rows, value, 0], counts[rows, value, 1]] for rows, value in table]},
                  fh)
    keep = ("unit", "k", "copies", "connectors", "route", "rows", "value", "chain_value", "result", "tool", "steps",
            "conflicts", "source", "loops", "length")
    with gzip.open(out / f"verdicts_{name}.jsonl.gz", "wt") as fh:
        for r in sorted(best.values(), key=lambda r: (r["rows"], -r["value"], r["route"])):
            more = ("unit", "k", "copies", "connectors", "chain_value")
            r = {**{k: v for k, v in listed[r["route"]].items() if k in more}, **r}
            fh.write(json.dumps({k: r[k] for k in keep if r.get(k) is not None}) + "\n")
    print(name, "listed", sum(counts[r, v, 0] for r, v in table), "pass the first test", len(best),
          dict(collections.Counter(r["result"] for r in best.values())))
