"""One main path of each mirror pair, and only those that are not of the record's make (issue 135).

The lister (allpaths.py) writes every main path in both reading directions.  This keeps the smaller of a text and its
mirror image, checks that every mirror image is present, and drops the main paths of the record's make (rows of 6, 4
and 3, joins 321 and [4321]), which every_path.md decided: kept are those with a row of 5 or a join 312, 231, 132 or
213.  Longest first.

usage: wider_new.py OUT.jsonl IN.jsonl [IN.jsonl ...]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm.routes import mirror  # noqa: E402


def record_make(text: str) -> bool:
    """No row of 5 and no join but 321 (written as nothing) and [4321]."""
    digits = re.sub(r"\[\d+\]", "", text)
    return "5" not in digits and all(j == "4321" for j in re.findall(r"\[(\d+)\]", text))


def new_only(paths: dict[str, dict]) -> tuple[list[dict], dict]:
    kept, pure, missing = [], 0, 0
    for t, d in paths.items():
        m = mirror(t)
        if m not in paths:
            missing += 1
            continue
        if t > m:
            continue
        if record_make(t):
            pure += 1
            continue
        kept.append(dict(route=t, rows=d["rows"], value=d["value"], palindrome=(t == m)))
    kept.sort(key=lambda d: (-d["rows"], -d["value"], d["route"]))
    return kept, dict(lines=len(paths), new=len(kept), record_make=pure, without_mirror=missing)


if __name__ == "__main__":
    by = {}
    for f in sys.argv[2:]:
        for x in open(f):
            d = json.loads(x)
            by[d["route"]] = d
    kept, info = new_only(by)
    with open(sys.argv[1], "w") as fh:
        for d in kept:
            fh.write(json.dumps(d) + "\n")
    print(json.dumps(info))
