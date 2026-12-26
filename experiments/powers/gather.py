"""Put several lists of this folder together: one table of counts and one verdict for every main path.

    python experiments/powers/gather.py NAME OUT_DIR DECIDED.jsonl[,MORE.jsonl] LIST.jsonl [LIST.jsonl ...]

The lists may differ in the number of copies, the rows and the joins (each LIST is one whole run of `powers.py`,
not a part).  Writes OUT_DIR/counts_NAME.json (one entry for every list: its settings, the steps of the search,
and by rows and value how many main paths were listed and how many pass the first test) and
OUT_DIR/verdicts_NAME.jsonl.gz (one line for every main path that passes the first test, once even if several
lists hold it: unit, copies, connectors, route, rows, value, result, tool, steps, source).
A main path that is "open" in one file of verdicts and decided in another keeps the decided one.
"""
from __future__ import annotations

import collections
import gzip
import json
import sys
from pathlib import Path

if __name__ == "__main__":
    name, out, decided, lists = sys.argv[1], Path(sys.argv[2]), sys.argv[3].split(","), sys.argv[4:]
    out.mkdir(parents=True, exist_ok=True)
    table, listed = [], {}
    for f in lists:
        c = json.load(open(f + ".counts.json"))
        assert c["nparts"] == 1, "a part, not a whole list"
        table.append({**{k: c[k] for k in ("copies", "mmax", "vmin", "joins", "rows", "connectors", "nodes")},
                      "seconds": round(c["seconds"]), "listed": sum(x[2] for x in c["counts"]),
                      "pass": sum(x[3] for x in c["counts"]), "counts": c["counts"]})
        for line in open(f):
            r = json.loads(line)
            if r["first_test"]:
                listed.setdefault(r["route"], r)
    best = {}
    for f in decided:
        for line in open(f):
            r = json.loads(line)
            if r["route"] in listed and (r["route"] not in best or best[r["route"]]["result"] == "open"):
                best[r["route"]] = r
    assert set(best) == set(listed), f"{len(set(listed) - set(best))} main paths without a verdict"
    with open(out / f"counts_{name}.json", "w") as fh:
        json.dump(table, fh)
    keep = ("unit", "copies", "connectors", "route", "rows", "value", "result", "tool", "steps", "conflicts", "source",
            "loops", "length")
    with gzip.open(out / f"verdicts_{name}.jsonl.gz", "wt") as fh:
        order = sorted(best.values(),
                       key=lambda r: (listed[r["route"]]["copies"], r["rows"], -r["value"], r["route"]))
        for r in order:
            r = {**{k: listed[r["route"]][k] for k in ("unit", "copies", "connectors")}, **r}
            fh.write(json.dumps({k: r[k] for k in keep if r.get(k) is not None}) + "\n")
    print(name, len(lists), "lists,", sum(t["listed"] for t in table), "listed (lists overlap),", len(best),
          "different main paths pass the first test", dict(collections.Counter(r["result"] for r in best.values())))
