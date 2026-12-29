"""Both ends of known main paths laid anew at once (issue 267; `extend.py` of issue 50 lays one end at a time).

From each given main path cut STRIP rows off each end, then lay back up to L rows at the left end (through the
mirror image) and up to L rows at the right end, at least one row at each, whose values add up to what was cut plus
DELTA (0 keeps the length of the string, -5 gives a string one letter longer), every way that lays without meeting a
1-cycle twice, and give each main path to the exact loop solver `settle`.  Main paths are laid once for the 1-cycles
they visit in order (as in extend.py, a main path and its mirror image can both be laid); OUT gets every one that is
not dead, once for a main path and its mirror image (`known`: one of the given main paths), and the last line of the
output the counts.

usage: two_ends.py GOAL L DELTA JOINS CAP PROCS OUT.jsonl STRIP
  GOAL, JOINS, CAP and PROCS as in extend.py
"""
from __future__ import annotations

import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extend import extensions, ident, join_codes, mirror, parse, read_routes, settle, unparse  # noqa: E402

N = 7


def cut(text: str, strip: int):
    """text without its last STRIP rows, and their value (rows of d 1-cycles d - 5, four-letter joins before them
    -5)."""
    rows = parse(text)
    val = sum(d - 5 for d, j in rows[-strip:]) - sum(5 for d, j in rows[-strip - 1:-1] if len(j) == 4)
    rows = rows[:-strip]
    rows[-1] = (rows[-1][0], "")
    return unparse(rows), val


def candidates(routes, L, delta, codes, strip, count):
    """Each distinct main path once (by the 1-cycles it visits), as texts; `count` collects the total."""
    seen = set()
    for route in routes:
        core, vr = cut(route, strip)
        core_m, vl = cut(mirror(core), strip)
        total = vr + vl + delta
        for d1 in range(total - L, L + 1):
            for left in extensions(core_m, L, d1, codes):
                t = mirror(left)
                for e, key in extensions(t, L, total - d1, codes, True):
                    if key not in seen:
                        seen.add(key)
                        count["extensions"] += 1
                        yield e


def run(args):
    text, cap = args
    r, loops, nodes = settle(text, N, 0, cap)
    return text, r, int(nodes)


def search(texts, cap, procs, out, known):
    """Settle every text; write those that are not dead (a main path that works once) to `out`."""
    t0 = time.time()
    res = {"works": 0, "dead": 0, "open": 0}
    found = {}
    with Pool(procs) as p, open(out, "w") as f:
        jobs = ((e, cap) for e in texts)
        for text, r, nodes in p.imap_unordered(run, jobs, chunksize=50):
            res[r] += 1
            if r == "dead":
                continue
            key = ident(text)
            if r == "works" and key in found:
                continue
            found[key] = text
            f.write(json.dumps({"route": text, "rows": len(parse(text)), "result": r, "nodes": nodes,
                                "known": key in known}) + "\n")
            f.flush()
    new = sum(k not in known for k in found)
    return res, len(found), new, time.time() - t0


if __name__ == "__main__":
    routes = read_routes(sys.argv[1])
    L, delta, spec = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    cap, procs = int(float(sys.argv[5])), int(sys.argv[6])
    strip = int(sys.argv[8])
    codes = join_codes(spec)
    assert all(mirror(mirror(r)) == r for r in routes)
    known = {ident(r) for r in routes}
    count = {"extensions": 0}
    res, distinct, new, sec = search(candidates(routes, L, delta, codes, strip, count), cap, procs, sys.argv[7], known)
    print(len(routes), "main paths,", count["extensions"], "extensions,", res, "| distinct that work or stay open:",
          distinct, "| of them not among the given ones:", new, f"| {sec:.0f}s")
