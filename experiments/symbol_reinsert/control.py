"""A control for the one-symbol move (issue 182): random greedy strings, far above the shortest.

Greedy: start from a random permutation and keep appending the fewest letters that reach a permutation not yet in
the string, ties broken at random.  Then `reinsert.fewest` for every symbol of that string (`first`), and the move
again and again, symbol by symbol, until no symbol can lose a copy (a local optimum of the move, proved).  Last,
`reinsert.others` for every symbol of the local optimum: is its placement the only one with that few copies?

If strings like these are local optima too, then that every symbol of the record sits in its fewest places says
little about the record.

    python experiments/symbol_reinsert/control.py N SEED COUNT OUT.jsonl [SECONDS]

One line per string: `n`, `seed`, `index`, `start` and `end` (lengths), `first` and `alt` (for each symbol),
`moves` (copies dropped on the way), `seconds`, `start_string`, `end_string`.  A string whose answers are not all
proofs (time ran out) says so in `first` or `alt`.
"""
from __future__ import annotations

import itertools
import json
import random
import sys
import time

import reinsert


def greedy(n: int, rng: random.Random) -> str:
    sym = "123456789"[:n]
    todo = {"".join(p) for p in itertools.permutations(sym)}
    s = "".join(rng.sample(sym, n))
    todo.discard(s)
    while todo:
        for k in range(1, n + 1):
            head = s[len(s) - (n - k):]
            cands = sorted(q for q in todo if q.startswith(head))
            if cands:
                s += rng.choice(cands)[n - k:]
                for i in range(len(s) - n - k + 1, len(s) - n + 1):
                    todo.discard(s[i:i + n])
                break
    return s


def descend(s: str, seconds: float):
    """-> (local optimum, copies dropped, True if every answer on the way was a proof)."""
    moves, proved = 0, True
    while True:
        better = False
        for z in sorted(set(s)):
            while True:
                r = reinsert.fewest(s, z, seconds)
                if r["result"] != "shorter":
                    proved &= r["result"] == "optimal"
                    break
                s, moves, better = r["string"], moves + len(s) - r["new_length"], True
        if not better:
            return s, moves, proved


def one(n: int, seed: int, index: int, s: str, seconds: float) -> dict:
    t0 = time.time()
    first = {z: reinsert.fewest(s, z, seconds)["result"] for z in sorted(set(s))}
    t, moves, proved = descend(s, seconds)
    alt = {}
    for z in sorted(set(t)):
        found, status, _ = reinsert.others(t, z, 20, seconds)
        alt[z] = dict(found=len(found), status=status)
    return dict(n=n, seed=seed, index=index, start=len(s), end=len(t), first=first, moves=moves, proved=proved,
                alt=alt, seconds=round(time.time() - t0, 1), start_string=s, end_string=t)


def main(argv):
    n, seed, count, out = int(argv[0]), int(argv[1]), int(argv[2]), argv[3]
    seconds = float(argv[4]) if len(argv) > 4 else 300.0
    rng = random.Random(seed)
    strings = [greedy(n, rng) for _ in range(count)]
    try:
        done = {json.loads(x)["index"] for x in open(out)}
    except FileNotFoundError:
        done = set()
    with open(out, "a") as fh:
        for i, s in enumerate(strings):
            if i in done:
                continue
            d = one(n, seed, i, s, seconds)
            fh.write(json.dumps(d) + "\n")
            fh.flush()
            print(json.dumps({k: v for k, v in d.items() if not k.endswith("string")}), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
