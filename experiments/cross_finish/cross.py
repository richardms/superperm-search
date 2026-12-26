"""Cross two finishes of the same main path.

A finish splits the 1-cycles off the main path into groups of five: each loop hangs from one 1-cycle and brings
in the other five.  Lay two finishes of the same main path over each other.  Where they differ, they differ in
PARTS: a set of loops of the first and a set of loops of the second that bring in exactly the same 1-cycles.
Swapping one part gives a set of loops that still brings in every 1-cycle exactly once; if it still hangs
together as a tree it is another finish.  No search is needed.

A swap learned from one pair can be applied to every finish that contains its first half, so the known
finishes of a main path are closed under all swaps (close).

usage: cross.py OUT.jsonl SOURCE [SOURCE...] [--cap N] [--rounds R]
       SOURCE: a file of strings (one per line; decoded with superperm.corpus.decode), or JSON lines with
       "route" and "loops" (as data/mirror_finish/strings_mirror.jsonl)
"""
from __future__ import annotations

import collections
import gzip
import itertools
import json
import sys
from pathlib import Path as _P

import numpy as np

sys.path.insert(0, str(_P(__file__).resolve().parents[2]))
from superperm.corpus import canonical, decode, relabel_from_start  # noqa: E402
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.kernel import tables  # noqa: E402
from superperm.perms import parse, perm_index_table, window_codes  # noqa: E402
from superperm.routes import build_string, lay  # noqa: E402


def loops_of(w: str, n: int = 7) -> list[int]:
    """The loops of a string that starts 12...n, read off the string: the 2-cycles in which it takes all n-1
    two-letter steps (a row of the main path takes at most n-2 of them)."""
    t = tables(n)
    idx = perm_index_table(n)[window_codes(parse(w, n), n)]
    pos = np.flatnonzero(idx >= 0)
    two = idx[pos][:-1][np.diff(pos) == 2]
    count = np.bincount(np.asarray(t.tc)[two], minlength=t.n_two_cycles)
    return [int(q) for q in np.flatnonzero(count == n - 1)]


class MainPath:
    def __init__(self, text: str, n: int = 7, start=0):
        self.text, self.n, self.start = text, n, start
        t = tables(n)
        L = lay(text, n, start)
        if L is None:
            raise ValueError("the main path meets a 1-cycle twice")
        self.on = frozenset(L.cycles)
        self.cycles = t.n_cycles
        self.members = [tuple(int(c) for c in row) for row in t.tc_cycles]

    def tree(self, loops) -> dict | None:
        """{loop: 1-cycle it hangs from}, or None if the loops do not bring in every 1-cycle once as a tree."""
        loops = set(loops)
        if len(self.on) + (self.n - 2) * len(loops) != self.cycles:
            return None
        by = collections.defaultdict(list)
        for q in loops:
            for c in self.members[q]:
                by[c].append(q)
        present, hang, frontier = set(self.on), {}, list(self.on)
        while frontier:
            c = frontier.pop()
            for q in by[c]:
                if q in hang:
                    continue
                if sum(1 for x in self.members[q] if x in present) != 1:
                    return None
                hang[q] = c
                for x in self.members[q]:
                    if x != c:
                        present.add(x)
                        frontier.append(x)
        return hang if len(hang) == len(loops) and len(present) == self.cycles else None

    def brings(self, q: int, h: int) -> tuple:
        return tuple(x for x in self.members[q] if x != h)

    def string(self, loops) -> str | None:
        w = build_string(self.text, sorted(int(q) for q in loops), self.n, self.start)
        return w if w and is_superpermutation(w, self.n) else None

    def parts(self, T1: dict, T2: dict) -> list[tuple[frozenset, frozenset]]:
        """The parts in which two finishes differ: pairs (loops of the first, loops of the second), each loop
        given with the 1-cycle it hangs from, that bring in the same 1-cycles."""
        A = {q: h for q, h in T1.items() if T2.get(q) != h}
        B = {q: h for q, h in T2.items() if T1.get(q) != h}
        own_a = {c: q for q, h in A.items() for c in self.brings(q, h)}
        own_b = {c: q for q, h in B.items() for c in self.brings(q, h)}
        seen, out = set(), []
        for q0 in A:
            if q0 in seen:
                continue
            k1, k2, stack = {q0}, set(), [(0, q0)]
            while stack:
                side, q = stack.pop()
                mine, other, target = (A, own_b, k2) if side == 0 else (B, own_a, k1)
                for c in self.brings(q, mine[q]):
                    o = other[c]
                    if o not in target:
                        target.add(o)
                        stack.append((1 - side, o))
            seen |= k1
            out.append((frozenset((q, A[q]) for q in k1), frozenset((q, B[q]) for q in k2)))
        return out


class Swaps:
    """A library of swaps (first half -> second half), found by any (loop, hang) of the first half."""

    def __init__(self):
        self.all = set()
        self.index = collections.defaultdict(list)

    def add(self, k1: frozenset, k2: frozenset) -> None:
        for a, b in ((k1, k2), (k2, k1)):
            if (a, b) not in self.all:
                self.all.add((a, b))
                self.index[min(a)].append((a, b))

    def learn(self, P: MainPath, T1: dict, T2: dict) -> None:
        for k1, k2 in P.parts(T1, T2):
            self.add(k1, k2)


def close(P: MainPath, finishes, cap: int = 20000, rounds: int = 2, extra=None) -> tuple[dict, Swaps]:
    """All finishes reached from the given ones by swaps.  rounds > 1: also learn swaps between the new
    finishes and the given ones, and go on.  extra: a function (P, tree) -> more swaps that apply to that
    finish and leave a tree (flips.flips_of).  -> ({frozenset of loops: tree}, the swaps)"""
    trees = {}
    for f in finishes:
        T = P.tree(f)
        if T is None:
            raise ValueError("a given finish is not a tree on this main path")
        trees[frozenset(int(q) for q in f)] = T
    given = list(trees)
    lib = Swaps()
    for a, b in itertools.combinations(given, 2):
        lib.learn(P, trees[a], trees[b])
    done_with = {}                                   # finish -> number of swaps in the library when it was expanded
    for r in range(rounds):
        queue = collections.deque(f for f in trees if done_with.get(f) != len(lib.all))
        while queue and len(trees) < cap:
            f = queue.popleft()
            T = trees[f]
            done_with[f] = len(lib.all)
            items = set(T.items())
            for item in list(items):
                for k1, k2 in lib.index.get(item, ()):
                    if not k1 <= items:
                        continue
                    g = frozenset((f - {q for q, _ in k1}) | {q for q, _ in k2})
                    if g in trees:
                        continue
                    Tg = P.tree(g)
                    if Tg is None:
                        continue
                    trees[g] = Tg
                    queue.append(g)
                    if len(trees) >= cap:
                        break
                if len(trees) >= cap:
                    break
            for k1, k2 in (extra(P, T) if extra else ()):
                g = frozenset((f - {q for q, _ in k1}) | {q for q, _ in k2})
                if g not in trees and len(trees) < cap:
                    trees[g] = P.tree(g)
                    queue.append(g)
        if r + 1 < rounds and len(trees) < cap:
            before = len(lib.all)
            fresh = [f for f in trees if f not in set(given)]
            for f in fresh:
                for g in given:
                    lib.learn(P, trees[f], trees[g])
            if len(lib.all) == before:
                break
    return trees, lib


def read(source: str, n: int = 7) -> dict[str, list[list[int]]]:
    """{main path: list of finishes (lists of loops)} from a file (plain or .gz) of strings, one per line, or of
    JSON lines with "route" and either "loops" (a list) or "string"."""
    out = collections.defaultdict(list)
    for line in (gzip.open if source.endswith(".gz") else open)(source, "rt"):
        line = line.strip()
        if not line:
            continue
        if line.startswith("{"):
            r = json.loads(line)
            if "route" not in r:
                continue
            if isinstance(r.get("loops"), list):
                out[r["route"]].append(sorted(int(q) for q in r["loops"]))
            elif "string" in r:
                for w in (r["string"], r["string"][::-1]):
                    loops = loops_of(relabel_from_start(w), n)
                    if build_string(r["route"], loops, n, 0) == relabel_from_start(w):
                        out[r["route"]].append(loops)
                        break
            continue
        try:
            got = decode(line.split()[0], n)
        except Exception:
            got = None
        if got:
            out[got[0].replace("-", "[4321]")].append(sorted(int(q) for q in got[1]))
    return out


def run(text: str, finishes, cap: int = 20000, rounds: int = 2, n: int = 7, extra=None) -> dict:
    """Close the finishes of one main path under swaps and build the new strings (one per class up to renaming
    and reversal)."""
    P = MainPath(text, n)
    given = {frozenset(f) for f in finishes}
    trees, lib = close(P, finishes, cap, rounds, extra)
    known = set()
    for f in given:
        w = P.string(f)
        assert w, "a given finish does not build a string"
        known.add(canonical(w))
    new = {}
    for f in trees:
        if f in given:
            continue
        w = P.string(f)
        if not w:
            continue
        c = canonical(w)
        if c not in known and c not in new:
            new[c] = dict(route=text, length=len(w), loops=sorted(f), string=w)
    return dict(route=text, given=len(given), given_classes=len(known), swaps=len(lib.all) // 2,
                finishes=len(trees), capped=len(trees) >= cap, new=list(new.values()))


if __name__ == "__main__":
    args = sys.argv[1:]
    cap = int(args[args.index("--cap") + 1]) if "--cap" in args else 20000
    rounds = int(args[args.index("--rounds") + 1]) if "--rounds" in args else 2
    skip = {i for flag in ("--cap", "--rounds") if flag in args for i in (args.index(flag), args.index(flag) + 1)}
    args = [a for i, a in enumerate(args) if i not in skip]
    out, sources = args[0], args[1:]
    groups = collections.defaultdict(list)
    for s in sources:
        for text, fins in read(s).items():
            groups[text].extend(fins)
    with open(out, "w") as f:
        for text, fins in sorted(groups.items(), key=lambda kv: (len(kv[0]), kv[0])):
            fins = [list(x) for x in {frozenset(x) for x in fins}]
            if len(fins) < 2:
                continue
            r = run(text, fins, cap, rounds)
            for x in r["new"]:
                f.write(json.dumps(x) + "\n")
            f.flush()
            print({k: v for k, v in r.items() if k != "new"}, "new strings:", len(r["new"]), flush=True)
