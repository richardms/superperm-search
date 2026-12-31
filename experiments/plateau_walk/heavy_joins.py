"""One letter shorter around the heavy joins of a string (issue 324).

A join is a step of three or more letters between two rows of a string's route; the ordinary join is the 321 one
(abcdefg -> defgcba), every other one is heavy.  Around a heavy join the two 1-cycles it links are grown at random,
seeded, over 1-cycles that share a 2-cycle (`grow`), to a region of SIZE 1-cycles, and the region is re-solved exactly
one letter shorter with the SAT model of issue 191 (`region.resolve`, joins of at most four letters), the rest of the
string kept as it is.  "none" proves that no string one letter shorter differs from the string only inside the region
(joins of at most four letters); "time" leaves the region undecided.  With `pairs`, two heavy joins at once (every
pair of which at least one is a four-letter join), a region of SIZE around each and their union re-solved.

    python experiments/plateau_walk/heavy_joins.py single STRINGS.txt SIZES SEEDS SECONDS OUT.jsonl
    python experiments/plateau_walk/heavy_joins.py pairs STRINGS.txt SIZE SEED SECONDS OUT.jsonl

STRINGS.txt: one string a line, numbered from 0 in file order.  SIZES and SEEDS: lists such as 20,40 or 1-3.  One
line per (string, join, size, seed), or per (string, pair of joins, size, seed): `index`, `step` (`steps`),
`weight` (`weights`), `ordinary`, `size`, `seed`, `status` ("improved", "none" or "time"), `nodes`, `free` (the
1-cycles freed), `seconds`; for "improved" the string found.  Lines already in OUT are skipped, so a run can stop and
go on.
"""
from __future__ import annotations

import json
import os
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "region_control"))
import region as R  # noqa: E402


def joins_of(route: list) -> list:
    """(index of the step, weight, ordinary?) for every step of 3 or more letters."""
    out = []
    for i, (p, q) in enumerate(zip(route, route[1:])):
        w = R.weight(p, q)
        if w >= 3:
            out.append((i, w, w == 3 and q == p[3:] + p[2] + p[1] + p[0]))
    return out


def grow(seed: set, size: int, nb: dict, rng: random.Random) -> set:
    """The seed 1-cycles grown to `size`: a random member of the frontier adds its neighbours (1-cycles sharing a
    2-cycle with it) in random order."""
    chosen = sorted(seed)
    seen, frontier = set(chosen), list(chosen)
    while len(chosen) < size and frontier:
        c = frontier.pop(rng.randrange(len(frontier)))
        nxt = sorted(nb[c] - seen)
        rng.shuffle(nxt)
        for d in nxt:
            if len(chosen) >= size:
                break
            seen.add(d)
            chosen.append(d)
            frontier.append(d)
    return set(chosen)


def region_around(route: list, steps: list, size: int, seed: int, index: int, nb: dict) -> set:
    """The region of `size` 1-cycles around each of the joins at `steps` (their union), each grown with the seed
    f"{seed}:{size}:{index}:{step}"."""
    free = set()
    for step in steps:
        p, q = route[step], route[step + 1]
        free |= grow({R.one_cycle(p), R.one_cycle(q)}, size, nb, random.Random(f"{seed}:{size}:{index}:{step}"))
    return free


def solve(route: list, free: set, seconds: float) -> tuple:
    """-> (status, string found or None, nodes)."""
    st, new, m = R.resolve(route, free, 4, seconds)
    return st, (None if new is None else R.string_of(new)), m


def parse_range(a: str) -> list:
    out = []
    for part in a.split(","):
        if "-" in part:
            lo, hi = part.split("-")
            out += list(range(int(lo), int(hi) + 1))
        else:
            out.append(int(part))
    return out


def main(argv: list) -> None:
    mode, src = argv[0], argv[1]
    if mode == "single":
        sizes, seeds, seconds, out = parse_range(argv[2]), parse_range(argv[3]), float(argv[4]), argv[5]
    else:
        sizes, seeds, seconds, out = [int(argv[2])], [int(argv[3])], float(argv[4]), argv[5]
    strings = ["".join(x.split()) for x in open(src) if x.strip()]
    done = set()
    if os.path.exists(out):
        for x in open(out):
            r = json.loads(x)
            done.add((r["index"], tuple(r["steps"]) if "steps" in r else r["step"], r["size"], r["seed"]))
    nb = R.neighbours(7)
    with open(out, "a") as fh:
        for i, s in enumerate(strings):
            route = R.route_of(s, 7)
            assert R.length_of(route) == len(s)
            heavy = [j for j in joins_of(route) if not j[2]]
            if mode == "single":
                todo = [((j[0],), (j[1],), j[2]) for j in heavy]
            else:
                todo = [((a[0], b[0]), (a[1], b[1]), False) for k, a in enumerate(heavy) for b in heavy[k + 1:]
                        if a[1] == 4 or b[1] == 4]
            for size in sizes:
                for steps, weights, ordinary in todo:
                    for seed in seeds:
                        key = (i, steps if mode == "pairs" else steps[0], size, seed)
                        if key in done:
                            continue
                        free = region_around(route, list(steps), size, seed, i, nb)
                        t0 = time.time()
                        st, t, m = solve(route, free, seconds)
                        d = dict(index=i, size=size, seed=seed, status=st, nodes=m, free=len(free),
                                 seconds=round(time.time() - t0, 2))
                        if mode == "single":
                            d.update(step=steps[0], weight=weights[0], ordinary=ordinary)
                        else:
                            d.update(steps=list(steps), weights=list(weights))
                        if t is not None:
                            d["string"] = t
                        fh.write(json.dumps(d) + "\n")
                        fh.flush()


if __name__ == "__main__":
    main(sys.argv[1:])
