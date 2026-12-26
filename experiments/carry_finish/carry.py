"""Carry a finish from one main path to another that differs from it at one end.

A finish of a main path is a set of loops.  Change a few rows at the right end of the main path: some 1-cycles
leave the path (they must now be brought in by loops), some join it (the loops that brought them in must go).
Every other loop of the old finish still fits.  Keep those, free some more around the change if wanted, and let
the exact search of every.py list every way to complete the rest.  Only result "complete" proves that the list for one
(main path, kept loops) is exhaustive. An empty complete list rules out only finishes containing those loops.

Left-end changes are right-end changes of the main path read backwards (`backwards`).

usage: carry.py FROM_ROUTE TO_ROUTE FINISHES [EXTRA 0] [CAP 2e6]
       FINISHES: any file that cross.read can read (strings, or JSON lines with route and loops)
"""
from __future__ import annotations

import itertools
import random
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "cross_finish"))
sys.path.insert(0, str(HERE.parents[1]))
from cross import MainPath, loops_of, read  # noqa: E402
from every import _usable, every  # noqa: E402
from superperm.corpus import relabel_from_start  # noqa: E402
from superperm.kernel import tables  # noqa: E402
from superperm.routes import build_string, join_table, lay, mirror, parse, unparse  # noqa: E402

JOINS3 = ("321", "312", "231", "132", "213")
JOINS4 = tuple("".join(p) for p in itertools.permutations("1234") if "".join(p) != "1234")


def backwards(text: str, loops, n: int = 7):
    """The same string read backwards and renamed to start 12...n: (main path, loops)."""
    w = build_string(text, sorted(int(q) for q in loops), n)
    if w is None:
        raise ValueError("not a finish of this main path")
    back = relabel_from_start(w[::-1])
    m = mirror(text)
    found = loops_of(back, n)
    if build_string(m, found, n) != back:
        raise ValueError("the mirrored main path does not rebuild the reversed string")
    return m, found


def value(text: str, n: int = 7) -> int:
    return lay(text, n).score


def end_changes(text: str, cut: int = 2, add: int = 3, gain: int = 0, joins=JOINS3, digits=(1, 2, 3, 4, 5, 6),
                n: int = 7, limit: int = 200_000) -> list[str]:
    """Main paths that keep all but the last `cut` rows (or fewer) of `text` and then go on for up to `add` rows
    of their own, with value = value of `text` + gain, without meeting a 1-cycle twice.  One text per different
    set of 1-cycles; the main path itself and other spellings of it are left out."""
    t = tables(n)
    cyc, w1i, w2 = t.cyc, t.w1_inv, t.w2
    jt = {j: join_table(n, j) for j in joins}
    rows = parse(text)
    base = lay(text, n)
    target = base.score + gain
    best = max(digits) - (n - 2)                       # most value one more row can add
    out, seen_sets = [], {frozenset(base.cycles)}
    for k in range(0, cut + 1):
        head = rows[:len(rows) - k]
        if not head:
            break
        H = lay(unparse(head[:-1] + [(head[-1][0], "")]), n)
        on0 = set(H.cycles)
        stack = [(H.end, H.score, (), frozenset())]
        while stack:
            x, v, tail, mine = stack.pop()
            if tail or k:
                if v == target:
                    s = frozenset(on0 | mine)
                    if s not in seen_sets:
                        seen_sets.add(s)
                        new = head[:-1] + [(head[-1][0], tail[0][1] if tail else "")]
                        new += [(d, tail[i + 1][1] if i + 1 < len(tail) else "") for i, (d, _) in enumerate(tail)]
                        out.append(unparse(new))
                        if len(out) >= limit:
                            return out
            if len(tail) >= add or v + best * (add - len(tail)) < target:
                continue
            for j in joins:
                e0 = int(jt[j][x])
                cost = (n - 2) * (len(j) - 3)
                e, got, xx = e0, [], x
                for d in range(1, max(digits) + 1):
                    c = int(cyc[e])
                    if c in on0 or c in mine or c in got:
                        break
                    got.append(c)
                    xx = int(w1i[e])
                    if d in digits:
                        stack.append((xx, v + d - (n - 2) - cost, tail + ((d, j),), mine | frozenset(got)))
                    e = int(w2[xx])
    return out


def carry(text_from: str, finish, text_to: str, extra: int = 0, cap: int = 2_000_000, most: int = 2000,
          n: int = 7, seed: int = 0) -> dict:
    """Finishes of `text_to` that keep every loop of `finish` (a finish of `text_from`) that still fits, less
    about `extra` more loops freed around the change.
    -> dict(result "complete" | "full" | "cap", finishes, nodes, kept, freed, lost, gained)"""
    A, B = MainPath(text_from, n), MainPath(text_to, n)
    T = A.tree(finish)
    if T is None:
        raise ValueError("not a finish of the first main path")
    t, L, ok = _usable(text_to, (), None, n, 0)
    lost, gained = A.on - B.on, B.on - A.on
    bringer = {c: q for q, h in T.items() for c in A.brings(q, h)}
    free = {bringer[c] for c in gained if c in bringer} | {q for q in T if not ok[q]}
    if extra:
        rnd = random.Random(seed)
        near = set(lost) | set(gained) | {c for q in free for c in A.members[q]}
        cands = [q for q in range(len(A.members)) if ok[q] and q not in T]
        goal = len(free) + extra
        while len(free) < goal:
            pick, score = None, -1
            rnd.shuffle(cands)
            for q in cands:
                more = {bringer[c] for c in A.members[q] if c in bringer} - free
                if not more or len(free | more) > goal + 2:
                    continue
                sc = sum(1 for c in A.members[q] if c in near) * 10 - len(more)
                if sc > score:
                    pick, score = (q, more), sc
            if pick is None:
                break
            free |= pick[1]
            near |= set(A.members[pick[0]]) | {c for q in pick[1] for c in A.members[q]}
    keep = [q for q in T if q not in free]
    r = every(text_to, keep=keep, cap=cap, most=most, n=n)
    return dict(result=r["result"], finishes=r["finishes"], nodes=r["nodes"], kept=len(keep), freed=len(free),
                lost=len(lost), gained=len(gained))


if __name__ == "__main__":
    a, b, source = sys.argv[1:4]
    extra = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    cap = int(float(sys.argv[5])) if len(sys.argv) > 5 else 2_000_000
    fins = read(source)[a]
    found = set()
    partial = 0
    for f in fins:
        r = carry(a, f, b, extra, cap)
        partial += r["result"] != "complete"
        found |= {tuple(x) for x in r["finishes"]}
    print(len(fins), "finishes carried,", len(found), "finishes of", b)
    if partial:
        print(f"Partial results: {partial} searches hit a step or finish limit.", file=sys.stderr)
    for f in sorted(found):
        print(list(f))
