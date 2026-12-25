"""Re-solve a freed region of a known finish with every loop allowed.

Pick a loop that is NOT in the finish, free the loops of the finish that bring in its 1-cycles, grow the freed
set around it to about K loops, and list every way to complete the rest (every.every with the other loops
kept).  The list for one region is proved complete.  Finishes are stiff: with a third of the loops freed there
are usually no other completions at all, and where there are, only a handful.

usage: regions.py ROUTE FINISHES.jsonl [K 40] [TRIES 150] [SEED 0]
       FINISHES.jsonl: any file that cross.read can read; prints the finishes that are new
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cross import MainPath, read  # noqa: E402
from every import _usable, every  # noqa: E402


def region(P: MainPath, ok, finish, seed_loop: int, k: int, rnd: random.Random) -> set:
    """About k loops of the finish around a loop that is not in it."""
    members = P.members
    T = P.tree(finish)
    bringer = {c: q for q, h in T.items() for c in P.brings(q, h)}
    near = set(members[seed_loop])
    free = {bringer[c] for c in near if c in bringer}
    cands = [q for q in range(len(members)) if ok[q] and q not in T]
    while len(free) < k:
        near |= {c for q in free for c in P.brings(q, T[q])}
        best, score = None, -1
        rnd.shuffle(cands)
        for q in cands:
            extra = {bringer[c] for c in members[q] if c in bringer} - free
            if not extra or len(free | extra) > k + 2:
                continue
            sc = sum(1 for c in members[q] if c in near) * 10 - len(extra)
            if sc > score:
                best, score = (q, extra), sc
        if best is None:
            break
        free |= best[1]
        near |= set(members[best[0]])
    return free


def neighbours(text: str, finishes, k: int = 40, tries: int = 150, cap: int = 2_000_000, seed: int = 0,
               n: int = 7) -> tuple[set, dict]:
    """Finishes reached from the given ones by re-solving `tries` regions of about k loops each.
    -> (new finishes as frozensets, counts)"""
    P = MainPath(text, n)
    t, L, ok = _usable(text, (), None, n, 0)
    rnd = random.Random(seed)
    given = {frozenset(int(q) for q in f) for f in finishes}
    new, stats = set(), dict(regions=0, complete=0, steps=0)
    order = sorted(given, key=sorted)
    for i in range(tries):
        F = order[i % len(order)]
        cands = [q for q in range(len(P.members)) if ok[q] and q not in F]
        free = region(P, ok, F, rnd.choice(cands), k, rnd)
        a = every(text, keep=[q for q in F if q not in free], cap=cap, most=5000, n=n)
        stats["regions"] += 1
        stats["complete"] += a["result"] == "complete"
        stats["steps"] += a["nodes"]
        new |= {frozenset(f) for f in a["finishes"]} - given
    return new, stats


if __name__ == "__main__":
    text, source = sys.argv[1], sys.argv[2]
    k = int(sys.argv[3]) if len(sys.argv) > 3 else 40
    tries = int(sys.argv[4]) if len(sys.argv) > 4 else 150
    seed = int(sys.argv[5]) if len(sys.argv) > 5 else 0
    fins = read(source)[text]
    new, stats = neighbours(text, fins, k, tries, seed=seed)
    print(stats, "given", len({frozenset(f) for f in fins}), "new finishes", len(new))
    for f in sorted(map(sorted, new)):
        print(f)
