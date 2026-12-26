"""One main path of each mirror pair, and only those that are not of the record's make (issue 135).

The lister (allpaths.py) writes every main path in both reading directions.  This keeps the smaller of a text and its
mirror image, checks that every mirror image is present, and drops the main paths of the record's make (rows of 6, 4
and 3, joins 321 and [4321]), which every_path.md decided: kept are those with a row of 5 or a join 312, 231, 132 or
213.  Longest first.

usage: wider_new.py OUT.jsonl IN.jsonl [IN.jsonl ...] [--drop wider|rows2]
With --drop wider (issue 146) the main paths of the wider make itself are dropped instead, which #135 decided:
kept are those with a row of 2 or a four-letter join other than [4321].  With --drop rows2 also those with rows of 2
and no other join are dropped: kept are those with a four-letter join other than [4321].
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm.routes import mirror  # noqa: E402


def record_make(text: str) -> bool:
    """Rows of 6, 4 and 3 only, and no join but 321 (written as nothing) and [4321]."""
    digits = re.sub(r"\[\d+\]", "", text)
    return set(digits) <= set("346") and all(j == "4321" for j in re.findall(r"\[(\d+)\]", text))


def wider_make(text: str) -> bool:
    """Rows of 6, 5, 4 and 3 only, and no join but those of three letters and [4321]."""
    digits = re.sub(r"\[\d+\]", "", text)
    return set(digits) <= set("3456") and all(len(j) == 3 or j == "4321" for j in re.findall(r"\[(\d+)\]", text))


def rows2_make(text: str) -> bool:
    """Rows of 6, 5, 4, 3 and 2 only, and no join but those of three letters and [4321]."""
    digits = re.sub(r"\[\d+\]", "", text)
    return set(digits) <= set("23456") and all(len(j) == 3 or j == "4321" for j in re.findall(r"\[(\d+)\]", text))


DROP = {"wider": wider_make, "rows2": rows2_make}


def new_only(paths: dict[str, dict], old=record_make) -> tuple[list[dict], dict]:
    kept, pure, missing = [], 0, 0
    for t, d in paths.items():
        m = mirror(t)
        if m not in paths:
            missing += 1
            continue
        if t > m:
            continue
        if old(t):
            pure += 1
            continue
        kept.append(dict(route=t, rows=d["rows"], value=d["value"], palindrome=(t == m)))
    kept.sort(key=lambda d: (-d["rows"], -d["value"], d["route"]))
    return kept, {"lines": len(paths), "new": len(kept), old.__name__: pure, "without_mirror": missing}


if __name__ == "__main__":
    args, drop = sys.argv[1:], record_make
    if "--drop" in args:
        i = args.index("--drop")
        drop, args = DROP[args[i + 1]], args[:i] + args[i + 2:]
    by = {}
    for f in args[1:]:
        for x in open(f):
            d = json.loads(x)
            by[d["route"]] = d
    kept, info = new_only(by, drop)
    with open(args[0], "w") as fh:
        for d in kept:
            fh.write(json.dumps(d) + "\n")
    print(json.dumps(info))
