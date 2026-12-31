"""Longer ends for known main paths (issue 50): does a family reach toward the Pantone end?

Every given working main path is extended at its right end (and, through its mirror image, at its left
end) by one to L more rows whose values sum to DELTA: 0 keeps the length of the string, -5 gives a string
one letter longer.  A row of d 1-cycles is worth d - 5 and a join of w letters costs 5 * (w - 3).  Each extension
that lays without meeting a 1-cycle twice is given to the exact loop solver `settle`.

One string can be written in more than one way when it has a join 132 or 213, so extensions are counted
by the 1-cycles they visit in order.  Those that work are also counted once for a main path and its mirror
image.

usage: extend.py GOAL L DELTA JOINS CAP PROCS OUT.jsonl [STRIP] [--include-empty]
  GOAL   take the working main paths of this length from data/route_training_set (5905), or a .jsonl
         file with a "route" on each line
  JOINS  all3 (the five joins of three letters) or all4 (these and the 23 joins of four letters)
  CAP    node cap of `settle` for each extension
  STRIP  first remove this many rows from the end and ask for their value back (a control: the known
         end must be found again)
  --include-empty  after a positive STRIP, also keep the bare truncation if its replacement value is zero.
                   L=0 with this flag tests just those truncations. Default is the historical nonempty search.
OUT.jsonl gets every extension that is not dead.
"""
from __future__ import annotations

import gzip
import json
import sys
import time
from hashlib import blake2b
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "sym_chains"))
from superperm.forest import settle  # noqa: E402
from superperm.kernel import tables  # noqa: E402
from superperm.routes import join_table, lay, mirror, parse, unparse  # noqa: E402
from chains import join_codes  # noqa: E402

N = 7


def known_routes(goal: int) -> list[str]:
    out = []
    for line in gzip.open(ROOT / "data" / "route_training_set" / "routes.jsonl.gz", "rt"):
        r = json.loads(line)
        if r["n"] == N and r["kind"] == "kernel" and r["label"] == "works" and r["goal"] == goal:
            out.append(r["route"])
    return out


def read_routes(src: str) -> list[str]:
    if src.isdigit():
        return known_routes(int(src))
    return [json.loads(line)["route"] for line in open(src)]


def join_cost(j: str) -> int:
    """Score penalty for a join at n=7 (no penalty at the open end)."""
    return 5 * (len(j) - 3) if j else 0


def cut_end(text: str, strip: int, delta: int) -> tuple[str, int]:
    """Return the shortened route and score to lay back, including the join into the cut."""
    if not strip:
        return text, delta
    rows = parse(text)
    if not 0 < strip < len(rows):
        raise ValueError("strip must leave at least one row")
    want = delta + sum(d - 5 - join_cost(j) for d, j in rows[-strip:]) - join_cost(rows[-strip - 1][1])
    rows = rows[:-strip]
    rows[-1] = (rows[-1][0], "")
    return unparse(rows), want


def extensions(text: str, L: int, delta: int, codes, with_key: bool = False, include_empty: bool = False) -> list:
    """Every text = `text` plus 1 to L rows of total value `delta` that lays without a collision.
    include_empty: also return `text` itself when delta is zero.
    with_key: pairs (text, key), where the key is a digest of the 1-cycles visited in order."""
    t = tables(N)
    cyc, w1i, w2 = t.cyc, t.w1_inv, t.w2
    JT = {c: join_table(N, c) for c in codes}
    k = lay(text, N)
    base = parse(text)
    head = np.array(k.cycles, np.int16).tobytes()
    out = []

    def rec(x, seen, added, cycles, val, depth):
        # x: the permutation the last row is left at; added: (join, row) pairs so far
        if (depth or include_empty) and val == delta:
            rows = [list(r) for r in base]
            for j, d in added:
                rows[-1][1] = "" if j == "321" else j
                rows.append([d, ""])
            e = unparse([tuple(r) for r in rows])
            out.append((e, blake2b(head + np.array(cycles, np.int16).tobytes(), digest_size=12).digest()) if with_key else e)
        if depth == L:
            return
        for j in codes:
            cost = join_cost(j)
            e = int(JT[j][x])
            new = []
            for d in range(1, N):
                c = int(cyc[e])
                if c in seen or c in new:
                    break
                new.append(c)
                xx = int(w1i[e])
                v = val + (d - 5) - cost
                if v + (L - depth - 1) >= delta:          # the rows still to come add at most 1 each
                    rec(xx, seen | set(new), added + [(j, d)], cycles + new, v, depth + 1)
                e = int(w2[xx])

    rec(k.end, set(k.cycles), [], [], 0, 0)
    return out


def ident(text: str):
    """The same for every way of writing one string, and for its mirror image."""
    return min(tuple(lay(text, N).cycles), tuple(lay(mirror(text), N).cycles))


def work(a):
    text, cap = a
    r, loops, nodes = settle(text, N, 0, cap)
    return text, r, int(nodes)


def candidates(routes, L, delta, codes, strip, count, include_empty=False):
    """Each distinct extension once; `count` collects the totals. Empty replacements are opt-in after a cut."""
    seen = set()
    for route in routes:
        for side, text in (("right", route), ("left", mirror(route))):
            text, want = cut_end(text, strip, delta)
            for e, key in extensions(text, L, want, codes, True, include_empty=include_empty and strip > 0):
                if key not in seen:
                    seen.add(key)
                    count["extensions"] += 1
                    yield e


def run(args):
    text, cap = args
    r, loops, nodes = settle(text, N, 0, cap)
    return text, r, int(nodes)


if __name__ == "__main__":
    include_empty = sys.argv[-1] == "--include-empty"
    if include_empty:
        sys.argv.pop()
    routes = read_routes(sys.argv[1])
    L, delta, spec, cap, procs = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], int(float(sys.argv[5])), int(sys.argv[6])
    strip = int(sys.argv[8]) if len(sys.argv) > 8 else 0
    if include_empty and strip <= 0:
        raise ValueError("--include-empty requires a positive STRIP")
    codes = join_codes(spec)
    t0 = time.time()
    known = {ident(r) for r in routes}
    count = {"extensions": 0}
    res = {"works": 0, "dead": 0, "open": 0}
    found = {}
    with Pool(procs) as p, open(sys.argv[7], "w") as f:
        jobs = ((e, cap) for e in candidates(routes, L, delta, codes, strip, count, include_empty=include_empty))
        for text, r, nodes in p.imap_unordered(run, jobs, chunksize=50):
            res[r] += 1
            if r == "dead":
                continue
            key = ident(text)                 # one string can be reached from both ends or from two main paths
            if r == "works" and key in found:
                continue
            found[key] = text
            f.write(json.dumps({"route": text, "rows": len(parse(text)), "result": r, "nodes": nodes,
                                "known": key in known}) + "\n")
            f.flush()
    new = sum(k not in known for k in found)
    print(len(routes), "main paths,", count["extensions"], "extensions,", res, "| distinct that work or stay open:", len(found),
          "| of them not among the given ones:", new, f"| {time.time() - t0:.0f}s")
