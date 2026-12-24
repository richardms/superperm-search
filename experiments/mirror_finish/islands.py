"""The island of every finish: all finishes reached from it by four-loop flips (issue 73), no search needed.

A finish found by the mirror search is its own mirror image.  A flip takes out four loops and puts in four
others; applied to one half only it gives a finish that is not its own mirror image, so the island of a seed
is a cloud of ordinary relatives around it.  A walk that ends by itself is a whole island.  A walk stopped at
the cap is a sample of one, and stopped walks of different seeds can overlap: count with `union`, not by
adding the walks up.

usage: islands.py MANY_ORDERS.jsonl.gz OUT.jsonl.xz [CAP 4000]
       MANY_ORDERS: the records of many_orders.py (fields route, loops, sha)
OUT: one line per walk: seed (fingerprint of the seed's string), route, complete (the walk ended by itself;
otherwise a round of flips brought it to CAP finishes or more and it was stopped, which says nothing about the
size of the island), finishes (lists of loops, the seed first), strings (the number of different strings they
give within this walk, up to renaming and reversal).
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
    """Yields one record per walk; a seed that lies in a walk already made is skipped."""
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


def union(recs) -> tuple[int, int]:
    """(different finishes, different strings) over all walks, every finish counted once.

    On one main path that is its own mirror image two finishes give the same string, up to renaming and
    reversal, exactly when one is the other's mirror image (the string read backwards).  The count inside
    every walk is checked against the count on built strings that `islands` stored."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from mirror import setup
    fins, strs, maps = set(), set(), {}
    for rec in recs:
        route = rec["route"]
        if route not in maps:
            D, why = setup(route)
            if D is None:
                raise ValueError(f"{route}: {why}")
            maps[route] = D["sq"].tolist()
        sq, local = maps[route], set()
        for f in rec["finishes"]:
            loops = tuple(sorted(f))
            fins.add((route, loops))
            local.add((route, min(loops, tuple(sorted(sq[q] for q in f)))))
        if "strings" in rec:
            assert len(local) == rec["strings"], (rec["seed"], len(local), rec["strings"])
        strs |= local
    return len(fins), len(strs)


if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]
    cap = int(sys.argv[3]) if len(sys.argv) > 3 else 4000
    rows = [json.loads(x) for x in gzip.open(src, "rt")]
    sizes, total, strings, recs = [], 0, 0, []
    with lzma.open(out, "wt") as f:
        for rec in islands(rows, cap):
            f.write(json.dumps(rec, separators=(",", ":")) + "\n")
            recs.append(rec)
            sizes.append(rec["size"])
            total += rec["size"]
            strings += rec["strings"]
            print(len(sizes), rec["route"], rec["seed"], rec["size"], rec["strings"],
                  "" if rec["complete"] else "(stopped at the cap)", flush=True)
    print("walks", len(sizes), "entries", total, "sum of the walks' string counts", strings, "sizes", sorted(sizes))
    print("counted once: finishes %d, strings %d" % union(recs))
