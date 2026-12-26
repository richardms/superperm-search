"""Why one symbol never hops on the known main paths of 5,905: the main path blocks its loops.

A loop can be used only if at most one of its 1-cycles lies on the main path (the 1-cycle it hangs from).  For
each symbol this counts the loops of that symbol that the main path leaves usable, and reads off the three
symbols that the main path is built on: the one that hops along the rows, the one in second place at the
3-letter steps, and the one in third place at the 4-letter steps.

usage: blocked.py [PATHS.jsonl from known_5905.py]      prints one summary
       blocked.py --table VALUE [SAMPLE]                the test "built like the record" (shape) on the working
                                                        and the proved-dead main paths of that value in the
                                                        route training set
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm.kernel import tables  # noqa: E402
from superperm.perms import all_perms  # noqa: E402
from superperm.routes import lay  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def usable_by_symbol(text: str, n: int = 7, start=0) -> list[int]:
    """For each symbol, the number of its loops with at most one 1-cycle on the main path and no edge of the
    main path in them."""
    t = tables(n)
    L = lay(text, n, start)
    hop = np.array([int(x[0]) for x in t.tc_names])
    hop -= hop.min()
    on = np.zeros(t.n_cycles, bool)
    on[L.cycles] = True
    hits = on[t.tc_cycles].sum(axis=1)
    hits[sorted(L.forbidden)] = 99
    return [int(((hits <= 1) & (hop == z)).sum()) for z in range(n)]


def levels(text: str, n: int = 7, start=0) -> tuple[int, int | None, int | None]:
    """(symbol that hops most along the rows, commonest second symbol where a three-letter join leaves,
    commonest third symbol where a four-letter join leaves), counted from 1."""
    P = all_perms(n)
    lo = int(P.min())
    L = lay(text, n, start)
    rows = collections.Counter(int(P[p][0]) - lo + 1 for p in L.exits2)
    second, third = collections.Counter(), collections.Counter()
    for p, e in L.joins.items():
        moved = next(k for k in range(1, n) if all(P[p][k + i] == P[e][i] for i in range(n - k)))
        if moved == 3:
            second[int(P[p][1]) - lo + 1] += 1
        elif moved == 4:
            third[int(P[p][2]) - lo + 1] += 1
    top = lambda c: c.most_common(1)[0][0] if c else None  # noqa: E731
    return top(rows), top(second), top(third)


def shape(text: str, n: int = 7, start=0) -> dict:
    """What a main path does to its most blocked symbol z (nothing here depends on how the symbols are named):
    usable = usable loops of z; front = times z hops in a row or stands first or second where a join leaves;
    untouched / complete = rings of z (its n(n-2)!/n loops) with none / all of their 1-cycles on the main path.
    like_record: usable <= 8, front == 0, untouched == 0, complete == 0.  All 91 known main paths of 5,905
    pass; it is a description of that family, not a test for having a finish."""
    t, P = tables(n), all_perms(n)
    lo = int(P.min())
    L = lay(text, n, start)
    hop = np.array([int(x[0]) for x in t.tc_names])
    hop -= hop.min()
    on = np.zeros(t.n_cycles, bool)
    on[L.cycles] = True
    raw = on[t.tc_cycles].sum(axis=1)
    hits = raw.copy()
    hits[sorted(L.forbidden)] = 99
    usable = [int(((hits <= 1) & (hop == z)).sum()) for z in range(n)]
    front = collections.Counter(int(P[p][0]) - lo for p in L.exits2)
    for p in L.joins:
        front[int(P[p][0]) - lo] += 1
        front[int(P[p][1]) - lo] += 1
    best = None
    for z in [z for z in range(n) if usable[z] == min(usable)]:
        rings = raw[hop == z]
        d = dict(symbol=z + 1, usable=usable[z], front=front.get(z, 0), untouched=int((rings == 0).sum()),
                 complete=int((rings == n - 1).sum()))
        if best is None or d["front"] < best["front"]:
            best = d
    best["like_record"] = best["usable"] <= 8 and best["front"] == 0 and best["untouched"] == 0 and best["complete"] == 0
    return best


def table(value: int, sample: int | None = None, seed: int = 0) -> None:
    import gzip
    import random
    groups = {"works": [], "dead, passes the fast test": [], "dead, fails the fast test": []}
    for line in gzip.open(ROOT / "data" / "route_training_set" / "routes.jsonl.gz", "rt"):
        r = json.loads(line)
        if r["n"] == 7 and r.get("kind") == "kernel" and r["score"] == value:
            if r["label"] == "works":
                groups["works"].append(r["route"])
            elif r["label"] == "dead":
                key = "passes" if "passes_fast_test" in (r.get("source") or []) else "fails"
                groups[f"dead, {key} the fast test"].append(r["route"])
    rng = random.Random(seed)
    print("| Main paths of value %d | Checked | One symbol has at most 8 usable loops | and it never stands in front | "
          "and every ring of it is touched, none complete |" % value)
    print("|---|---|---|---|---|")
    for name, routes in groups.items():
        if sample and len(routes) > sample:
            routes = rng.sample(routes, sample)
        f = [shape(x) for x in routes]
        a = sum(1 for x in f if x["usable"] <= 8)
        b = sum(1 for x in f if x["usable"] <= 8 and x["front"] == 0)
        c = sum(1 for x in f if x["like_record"])
        pct = lambda k: f"{k:,} ({100 * k / len(f):.1f}%)" if f else "0"  # noqa: E731
        print(f"| {name} | {len(f):,} | {pct(a)} | {pct(b)} | {pct(c)} |")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--table":
        table(int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else None)
        sys.exit()
    src = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "data" / "never_hop" / "known_5905_paths.jsonl")
    paths = [r for r in map(json.loads, open(src)) if not r.get("summary")]
    left, third_is_z, second_hops, lv = collections.Counter(), 0, [], collections.Counter()
    for r in paths:
        z = r["never_hop"][0]
        u = usable_by_symbol(r["route"])
        left[u[z - 1]] += 1
        a, b, c = levels(r["route"])
        lv[(a, b, c, z)] += 1
        third_is_z += c == z
        others = [x for i, x in enumerate(u) if i != z - 1]
        second_hops.append((min(others), max(others)))
    print("main paths:", len(paths))
    print("usable loops of the never-hopping symbol -> number of main paths:", dict(sorted(left.items())))
    print("usable loops of each other symbol: from", min(a for a, b in second_hops), "to", max(b for a, b in second_hops))
    print("(row symbol, second at 3-letter joins, third at 4-letter joins, never-hopping symbol) -> main paths:", dict(lv))
    print("the never-hopping symbol is the third one at the 4-letter joins:", third_is_z, "of", len(paths))
