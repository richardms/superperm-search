"""The island of every finish: all finishes reached from it by four-loop flips (issue 73), no search needed.

A finish found by the mirror search is its own mirror image.  A flip takes out four loops and puts in four
others; applied to one half only it gives a finish that is not its own mirror image, so the island of a seed
is a cloud of ordinary relatives around it.  Capped walks from different seeds can overlap.

usage: islands.py MANY_ORDERS.jsonl.gz OUT.jsonl.xz [CAP 4000]
       MANY_ORDERS: the records of many_orders.py (fields route, loops, sha)
OUT: one line per walk. Fields include seed, route, complete, finishes (loop lists, seed first) and
strings (distinct up to renaming and reversal within this walk). A false complete flag means the
threshold was reached, possibly exceeded by the final batch of flips. It gives no exact island size.
Build a string with superperm.routes.build_string(route, loops, 7, 0).
"""
from __future__ import annotations

import gzip
import json
import lzma
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments" / "cross_finish"))
sys.path.insert(0, str(ROOT))
from cross import MainPath  # noqa: E402
from flips import close_flips  # noqa: E402
from superperm.corpus import canonical  # noqa: E402


def islands(rows: list[dict], cap: int = 4000, count_strings: bool = True):
    """Yields one record per island; a seed that lies in an island already walked is skipped."""
    paths, seen = {}, {}
    for r in rows:
        P = paths.setdefault(r["route"], MainPath(r["route"]))
        f0 = frozenset(r["loops"])
        if (r["route"], f0) in seen:
            continue
        trees = close_flips(P, [r["loops"]], cap)
        for f in trees:
            seen[(r["route"], f)] = r["sha"]
        fins = [sorted(f0)] + sorted(sorted(f) for f in trees if f != f0)
        rec = dict(seed=r["sha"], route=r["route"], never_hop=r.get("never_hop"), complete=len(trees) < cap,
                   size=len(fins))
        if count_strings:
            rec["strings"] = len({canonical(P.string(f)) for f in fins})
        rec["finishes"] = fins
        yield rec


if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]
    cap = int(sys.argv[3]) if len(sys.argv) > 3 else 4000
    rows = [json.loads(x) for x in gzip.open(src, "rt")]
    sizes, total, strings = [], 0, 0
    with lzma.open(out, "wt") as f:
        for rec in islands(rows, cap):
            f.write(json.dumps(rec, separators=(",", ":")) + "\n")
            sizes.append(rec["size"])
            total += rec["size"]
            strings += rec["strings"]
            print(len(sizes), rec["route"], rec["seed"], rec["size"], rec["strings"],
                  "" if rec["complete"] else "(cap reached)", flush=True)
    print("walks", len(sizes), "finish entries", total, "sum of per-walk string counts", strings,
          "sizes", sorted(sizes))
