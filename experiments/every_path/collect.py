"""Put a full list and its verdicts into data/every_path.

    python experiments/every_path/collect.py NAME OUT_DIR DECIDED.jsonl[,MORE.jsonl] KEPT.jsonl COUNTS.json [...]

KEPT is the file of canon.py (one main path of each mirror pair), COUNTS the `.counts.json` files of the lister's
parts, DECIDED the output of experiments/long_palindromes/decide.py (a later file wins over an earlier one, and a
verdict wins over "open").  Writes counts_NAME.json (by rows and value: listed and passing in both reading
directions, kept, and how the kept ones were decided) and verdicts_NAME.jsonl.gz (one line for every kept main
path: route, rows, value, palindrome, result, tool, steps or conflicts).
"""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path


def collect(decided, kept, counts):
    verdict = {}
    for name in decided:
        with open(name) as fh:
            for r in map(json.loads, fh):
                old = verdict.get(r["route"])
                if old is None or old["result"] == "open" or r["result"] != "open":
                    verdict[r["route"]] = r
    lines, table = [], {}
    head = {}
    parts = set()
    for name in counts:
        d = json.load(open(name))
        for k in ("mmax", "vmin", "joins", "rows", "gain"):
            assert head.setdefault(k, d[k]) == d[k], f"{name}: another list ({k})"
        head["nodes"] = head.get("nodes", 0) + d["nodes"]
        head["seconds"] = round(head.get("seconds", 0) + d["seconds"], 1)
        head["parts"] = head.get("parts", 0) + 1
        if d["nparts"] != len(counts):
            raise ValueError(f"{name}: expected {d['nparts']} parts, got {len(counts)}")
        parts.add(d["part"])
        for m, v, a, b in d["counts"]:
            row = table.setdefault((m, v), dict(rows=m, value=v, listed=0, first_test=0, kept=0, palindromes=0))
            row["listed"] += a
            row["first_test"] += b
    if not counts or parts != set(range(len(counts))):
        raise ValueError("expected each part number exactly once")
    with open(kept) as fh:
        for r in map(json.loads, fh):
            v = verdict.get(r["route"], {"result": "open", "tool": "none"})
            line = dict(route=r["route"], rows=r["rows"], value=r["value"], palindrome=r["palindrome"],
                        result=v["result"], tool=v["tool"])
            for k in ("steps", "conflicts", "length", "loops"):
                if v.get(k) is not None and (k != "steps" or v["tool"] == "settle"):
                    line[k] = v[k]
            lines.append(line)
            row = table[(r["rows"], r["value"])]
            row["kept"] += 1
            row["palindromes"] += r["palindrome"]
            row[v["result"]] = row.get(v["result"], 0) + 1
    for row in table.values():
        assert row["first_test"] == 2 * row["kept"] - row["palindromes"], row
    head["by_rows_and_value"] = [table[k] for k in sorted(table)]
    for k in ("listed", "first_test", "kept", "palindromes", "dead", "works", "open"):
        head[k] = sum(row.get(k, 0) for row in table.values())
    return head, lines


if __name__ == "__main__":
    name, out = sys.argv[1], Path(sys.argv[2])
    head, lines = collect(sys.argv[3].split(","), sys.argv[4], sys.argv[5:])
    out.mkdir(parents=True, exist_ok=True)
    json.dump(head, open(out / f"counts_{name}.json", "w"), indent=1)
    with gzip.open(out / f"verdicts_{name}.jsonl.gz", "wt", compresslevel=9) as fh:
        for line in lines:
            fh.write(json.dumps(line) + "\n")
    print({k: head[k] for k in ("listed", "first_test", "kept", "palindromes", "dead", "works", "open")}, flush=True)
