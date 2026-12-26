"""Merge the result files of run_list.py into one table of verdicts, one line per (family, main path, barred symbols).

usage: verdicts.py OUT.jsonl.gz FAMILY=RESULTS.jsonl[,MORE.jsonl...] [FAMILY=...]
       FAMILY: plain (all finishes in mirror pairs), one (one symbol barred in loops), two (two symbols barred in loops)
A case keeps its decided result ("works" or "dead"); a case that is only "open" keeps the run with the most steps.
"dead" is a proof for that family only.  Strings are not copied (collect.py does that).
"""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm.routes import lay  # noqa: E402


def merge(groups: dict[str, list[str]]) -> list[dict]:
    best, shape = {}, {}
    for family, paths in groups.items():
        for path in paths:
            for line in open(path):
                r = json.loads(line)
                if r.get("result") not in ("works", "dead", "open"):
                    continue
                still = r.get("still") or []
                still = (still,) if isinstance(still, int) else tuple(sorted(still))
                route = r["route"]
                if route not in shape:
                    L = lay(route, 7, 0)
                    shape[route] = (tuple(L.cycles), len(L.rows), int(L.score))
                key = (family, shape[route][0], still)
                old = best.get(key)
                if old is None or (old["result"] == "open" and (r["result"] != "open" or r["nodes"] > old["steps"])):
                    best[key] = dict(family=family, route=route, rows=shape[route][1], value=shape[route][2],
                                     never_hop=list(still), result=r["result"], steps=int(r["nodes"]))
    return sorted(best.values(), key=lambda r: (r["family"], -r["value"], r["rows"], r["route"], r["never_hop"]))


if __name__ == "__main__":
    groups: dict[str, list[str]] = {}
    for arg in sys.argv[2:]:
        family, files = arg.split("=", 1)
        groups.setdefault(family, []).extend(files.split(","))
    rows = merge(groups)
    with gzip.open(sys.argv[1], "wt") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    table: dict[tuple, dict[str, int]] = {}
    for r in rows:
        cell = table.setdefault((r["family"], r["value"]), {})
        cell[r["result"]] = cell.get(r["result"], 0) + 1
    for key in sorted(table):
        print(key, table[key])
