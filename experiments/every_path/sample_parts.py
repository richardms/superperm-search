"""A systematic sample of a complete list of main paths that is too long to decide (issue 140).

allpaths.py splits its depth-first search into parts by the prefixes of the first SPLIT rows: part p of P holds
every P-th prefix in the order of the search, so a part is spread over the whole list.  With the default split at
8 rows there are only a few thousand prefixes. A deeper split gives more prefixes but part sizes can still
vary widely.
For each part given this lists every main path of exactly VALUE with MINROWS to MMAX rows that passes the first
test, and draws up to K at random per row count (seeded by the part). Paths in smaller groups have higher sampling
fractions until the entire group is taken.

usage: sample_parts.py MMAX VALUE MINROWS NPARTS K OUT.jsonl PART [PART ...] [--make JOINS ROWS] [--split S]
       (the record make by default: rows 6/4/3, joins 321 and [4321]; --make all3,4321 6543 is the wider make of
       issue 135; split at S = 16 rows by default).  OUT.parts.jsonl gets the size of each part.  Restartable.
Each part walks all prefixes of fewer than S rows to find its own, and its step count leaves that walk out (but for
part 0); with many joins and rows a split at 16 rows makes the walk the larger cost, so a smaller S suits the wider
make.
"""
from __future__ import annotations

import json
import os
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "powers"))
import allpaths  # noqa: E402
from powers import join_codes  # noqa: E402

SPLIT_AT = 16


def sample(mmax, value, minrows, nparts, k, part, joins=("321", "4321"), rows=(6, 4, 3), gain=None, split_at=SPLIT_AT):
    """-> (drawn [(text, rows, in the part)], size of the part {rows: passing}, steps)."""
    found, _, nodes = allpaths.grow(mmax, value, list(joins), list(rows), part, nparts, gain=gain, room=8_000_000,
                                    split_at=split_at)
    by = {}
    for text, v, m, good in found:
        if good and v == value and m >= minrows:
            by.setdefault(m, []).append(text)
    rnd = random.Random(part)
    drawn = [(text, m, len(by[m])) for m in sorted(by) for text in rnd.sample(by[m], min(k, len(by[m])))]
    return drawn, {m: len(v) for m, v in sorted(by.items())}, int(nodes)


if __name__ == "__main__":
    args = sys.argv[1:]
    make = ("321,4321", "643")
    if "--make" in args:
        i = args.index("--make")
        make, args = (args[i + 1], args[i + 2]), args[:i] + args[i + 3:]
    split_at = SPLIT_AT
    if "--split" in args:
        i = args.index("--split")
        split_at, args = int(args[i + 1]), args[:i] + args[i + 2:]
    mmax, value, minrows = int(args[0]), int(args[1]), int(args[2])
    nparts, k, out = int(args[3]), int(args[4]), args[5]
    sizes = out + ".parts.jsonl"
    done = {json.loads(x)["part"] for x in open(sizes)} if os.path.exists(sizes) else set()
    joins, rows = join_codes(make[0]), [int(ch) for ch in make[1]]
    gain = allpaths.gains(joins, rows, mmax)
    for p in map(int, args[6:]):
        if p in done:
            continue
        t = time.time()
        drawn, size, nodes = sample(mmax, value, minrows, nparts, k, p, joins, rows, gain=gain, split_at=split_at)
        with open(out, "a") as fh:
            for text, m, of in drawn:
                fh.write(json.dumps(dict(route=text, rows=m, value=value, part=p, nparts=nparts, of=of)) + "\n")
        with open(sizes, "a") as fh:
            fh.write(json.dumps(dict(part=p, nparts=nparts, nodes=nodes, seconds=round(time.time() - t, 1),
                                     passing=size)) + "\n")
        print(p, nodes, sum(size.values()), round(time.time() - t), "s", flush=True)
