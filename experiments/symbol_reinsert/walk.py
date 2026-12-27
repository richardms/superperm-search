"""A breadth-first walk with the exact one-symbol moves (issue 182): how far do they reach from a string?

From every string of a round and every symbol z: `reinsert.others` (every other placement of z with no more
copies, so strings of the same length or shorter) and `uphill.moves` (one copy more, giving up an own gap), kept
up to MAXLEN letters.  Strings are told apart by canonical form (`superperm.corpus.canonical`).  The walk stops
after DEPTH rounds or when a round brings nothing new.

    python experiments/symbol_reinsert/walk.py STRING_FILE MAXLEN DEPTH [OUT.jsonl]

prints one line for each round (new strings by length, all strings seen, the shortest length seen) and writes the
new strings to OUT.  At five and six symbols a move takes well under a second.
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

import reinsert
import uphill

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm.corpus import canonical  # noqa: E402


def walk(start: str, maxlen: int, depth: int, seconds: float = 60.0):
    """Yields (round, list of (string, symbol, length of the string it came from)) for each round."""
    seen = {canonical(start)}
    level = [start]
    for d in range(1, depth + 1):
        nxt = []
        for s in level:
            for z in sorted(set(s)):
                alts, status, _ = reinsert.others(s, z, 10_000, seconds)
                assert status == "complete"
                ups = []
                if len(s) < maxlen:
                    found, ustatus, _ = uphill.moves(s, z, 10_000, seconds)
                    assert ustatus == "complete"
                    ups = [t for t, _, _ in found]
                for t in alts + ups:
                    c = canonical(t)
                    if c not in seen and len(t) <= maxlen:
                        seen.add(c)
                        nxt.append((t, z, len(s)))
        yield d, nxt
        level = [t for t, _, _ in nxt]
        if not level:
            break


def main(argv):
    s = "".join(open(argv[0]).read().split())
    maxlen, depth = int(argv[1]), int(argv[2])
    out = open(argv[3], "w") if len(argv) > 3 else None
    total, shortest = 1, len(s)
    for d, new in walk(s, maxlen, depth):
        total += len(new)
        shortest = min([shortest] + [len(t) for t, _, _ in new])
        by_length = dict(sorted(collections.Counter(len(t) for t, _, _ in new).items()))
        print(json.dumps(dict(round=d, new=len(new), by_length=by_length, seen=total, shortest=shortest)), flush=True)
        if out:
            for t, z, came in new:
                out.write(json.dumps(dict(round=d, z=z, came_from_length=came, length=len(t), string=t)) + "\n")
    if out:
        out.close()


if __name__ == "__main__":
    main(sys.argv[1:])
