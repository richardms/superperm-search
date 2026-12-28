"""Gather the parts of one run of `longpaths`: one main path of each mirror pair, and the counts.

    python experiments/long_paths/collect.py OUT.jsonl COUNTS.json MINROWS PART.txt [PART.txt ...]

The lister writes a main path in the reading direction whose first half has at least the value of its last half,
and in both when the two are equal; here the smaller of the text and its mirror image is kept, once.  OUT.jsonl
gets the main paths of MINROWS rows or more ({"route", "rows", "value"}; the shorter ones are counted only).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from superperm.routes import mirror  # noqa: E402


def gather(parts):
    seen, info = {}, []
    for f in parts:
        info.append(json.loads(Path(f + ".json").read_text()))
        for line in open(f):
            text, rows, value = line.split()
            m = mirror(text)
            seen[min(text, m)] = (int(rows), int(value), text == m)
    return seen, info


if __name__ == "__main__":
    out, counts, minrows, parts = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4:]
    seen, info = gather(parts)
    first = info[0]
    assert sorted(i["part"] for i in info) == list(range(first["nparts"])), "parts missing"
    assert all((i["mmax"], i["vmin"], i["nparts"], i["split"], i["tests"]) ==
               (first["mmax"], first["vmin"], first["nparts"], first["split"], first["tests"]) for i in info)
    by_rows = {}
    for i in info:
        for rows, value, listed, passed in i["counts"]:
            c = by_rows.setdefault(rows, {"rows": rows, "listed": 0, "pass": 0, "different": 0, "palindromes": 0})
            c["listed"] += listed
            c["pass"] += passed
    with open(out, "w") as fh:
        for text, (rows, value, pal) in sorted(seen.items(), key=lambda kv: (kv[1][0], kv[0])):
            by_rows[rows]["different"] += 1
            by_rows[rows]["palindromes"] += pal
            if rows >= minrows:
                fh.write(json.dumps({"route": text, "rows": rows, "value": value}) + "\n")
    summary = {k: first[k] for k in ("mmax", "vmin", "tests", "slack", "window", "nparts", "split")}
    summary.update(steps=sum(i["steps"] for i in info), window_steps=sum(i["window_steps"] for i in info),
                   seconds=round(sum(i["seconds"] for i in info)), different=len(seen),
                   by_rows=[by_rows[r] for r in sorted(by_rows)])
    Path(counts).write_text(json.dumps(summary, indent=1) + "\n")
    print(summary["steps"], "steps,", len(seen), "different main paths,", summary["seconds"], "core-seconds")
