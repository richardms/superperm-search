"""Walks at equal length with exact region re-solves (issue 194).

Each step grows a region at random (`region_around` of issue 191, from a seed 1-cycle) and re-solves it exactly
(`region_plateau.resolve`): a shorter string if the region has one; else a different route of the same length, and
the walk moves there; else the walk stays.  This is large neighbourhood search on the plateau of strings of one
length, where a sweep of regions (issue 191) stops at the first string none of its regions can shorten.

Two kinds of walk:
- `walk` (FOCUS): with chance FOCUS the next region grows from a 1-cycle whose step the last move changed (Codex's
  suggestion on #194), else from a random one;
- `walk_up` (UP, PUP): when a region gives nothing shorter, with chance PUP and while the string is fewer than UP
  letters above the shortest one met, the walk may also take a route one letter longer.  With UP 0 every region seed
  is random, as in the first walks.

    python experiments/region_walk/region_walk.py focus N STARTS.txt INDEX SIZE STEPS SECONDS SEED FOCUS OUT.jsonl
    python experiments/region_walk/region_walk.py up N STARTS.txt INDEX SIZE STEPS SECONDS SEED UP PUP OUT.jsonl

OUT gets one line per move: `step`, `length`, `fresh` (a string the walk had not met before, up to renaming the
symbols and reading backwards), `string` (when fresh or shorter than before the move) and, for `focus`, `changed`
(the 1-cycles whose steps the move changed).  Standard output gets a summary every 50 steps: `distinct` (different
strings met, the start included), `shorter`, `moved`, `up` (for `up`), `none` (regions proved to give no other
route), `time` (re-solves that ran out of time).  Each re-solve gets SECONDS; joins take at most 4 letters.
"""
from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "region_control"))
sys.path.insert(0, str(HERE))
import region as R  # noqa: E402
import region_plateau as P  # noqa: E402


def canon(t: str) -> str:
    """The string up to renaming the symbols and reading backwards: rename by first appearance, take the smaller."""
    out = []
    for u in (t, t[::-1]):
        m = {}
        out.append("".join(m.setdefault(c, str(len(m) + 1)) for c in u))
    return min(out)


def is_superpermutation(t: str, n: int) -> bool:
    return len({t[i:i + n] for i in range(len(t) - n + 1) if len(set(t[i:i + n])) == n}) == math.factorial(n)


def walk(s: str, n: int, size: int, steps: int, seconds: float, seed: int, focus: float, out, log=None):
    """The FOCUS walk from string s; writes the moves to the open file `out`, summaries to `log` (a function)."""
    changed = []
    route = R.route_of(s, n)
    nb = R.neighbours(n)
    cycles = sorted(nb)
    rng = random.Random(seed)
    seen = {canon(R.string_of(route))}
    best = R.length_of(route)
    counts = {"shorter": 0, "moved": 0, "none": 0, "time": 0}
    for step in range(1, steps + 1):
        c = rng.choice(changed) if changed and rng.random() < focus else rng.choice(cycles)
        free = R.region_around(c, size, nb, random.Random(rng.random()))
        L = R.length_of(route)
        st, new, m = P.resolve(route, free, 4, seconds, target=L - 1)
        if st == "improved":
            counts["shorter"] += 1
        elif st == "none":
            st, new, m = P.resolve(route, free, 4, seconds, target=L, different=True)
            if st == "improved":
                counts["moved"] += 1
        if st == "improved":
            old = {route[i]: route[i + 1] for i in range(len(route) - 1)}
            nxt = {new[i]: new[i + 1] for i in range(len(new) - 1)}
            changed = sorted({R.one_cycle(p) for p in old if nxt.get(p) != old[p]}
                             | {R.one_cycle(old[p]) for p in old if nxt.get(p) != old[p]})
            route = new
            t = R.string_of(route)
            assert is_superpermutation(t, n)
            key = canon(t)
            fresh = key not in seen
            seen.add(key)
            best = min(best, len(t))
            out.write(json.dumps(dict(step=step, length=len(t), fresh=fresh, changed=len(changed),
                                      string=t if len(t) < L or fresh else None)) + "\n")
            out.flush()
        else:
            counts[st] += 1
        if log and (step % 50 == 0 or step == steps):
            log(dict(step=step, length=R.length_of(route), best=best, distinct=len(seen), **counts))
    return route, seen


def walk_up(s: str, n: int, size: int, steps: int, seconds: float, seed: int, up: int, pup: float, out, log=None):
    """The UP walk from string s (UP 0: random regions only); output as for `walk`, without `changed`."""
    route = R.route_of(s, n)
    nb = R.neighbours(n)
    cycles = sorted(nb)
    rng = random.Random(seed)
    seen = {canon(R.string_of(route))}
    best = R.length_of(route)
    counts = {"shorter": 0, "moved": 0, "up": 0, "none": 0, "time": 0}
    for step in range(1, steps + 1):
        c = rng.choice(cycles)
        free = R.region_around(c, size, nb, random.Random(rng.random()))
        L = R.length_of(route)
        st, new, m = P.resolve(route, free, 4, seconds, target=L - 1)
        if st == "improved":
            counts["shorter"] += 1
        elif st == "none":
            goal = L + 1 if L + 1 <= best + up and rng.random() < pup else L
            st, new, m = P.resolve(route, free, 4, seconds, target=goal, different=True)
            if st == "improved":
                counts["up" if R.length_of(new) > L else "moved"] += 1
        if st == "improved":
            route = new
            t = R.string_of(route)
            assert is_superpermutation(t, n)
            key = canon(t)
            fresh = key not in seen
            seen.add(key)
            record = len(t) < best
            best = min(best, len(t))
            out.write(json.dumps(dict(step=step, length=len(t), fresh=fresh,
                                      string=t if record or fresh else None)) + "\n")
            out.flush()
        else:
            counts[st] += 1
        if log and (step % 50 == 0 or step == steps):
            log(dict(step=step, length=R.length_of(route), best=best, distinct=len(seen), **counts))
    return route, seen


def main(argv):
    kind = argv[0]
    n, path, idx, size, steps, seconds, seed = argv[1:8]
    n, idx, size, steps, seconds, seed = int(n), int(idx), int(size), int(steps), float(seconds), int(seed)
    s = [x.strip() for x in open(path) if x.strip()][idx]

    def log(d):
        print(json.dumps(d), flush=True)

    if kind == "focus":
        focus, out = float(argv[8]), argv[9]
        with open(out, "w") as fh:
            walk(s, n, size, steps, seconds, seed, focus, fh, log)
    elif kind == "up":
        up, pup, out = int(argv[8]), float(argv[9]), argv[10]
        with open(out, "w") as fh:
            walk_up(s, n, size, steps, seconds, seed, up, pup, fh, log)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
