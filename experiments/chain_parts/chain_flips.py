"""Four-loop flips on a finish that has closed chains or a ring (issues 112 and 117).

    python experiments/chain_parts/chain_flips.py STRINGS.jsonl OUT.jsonl [CAP]

The row/column flip of `experiments/cross_finish/flips.py` exchanges four loops for four others that bring the same
twenty 1-cycles.  It needs no search and keeps every other part of the string.  Here it is applied to the strings of
`data/chain_parts/strings.jsonl`: the root is the main path with its closed chains.  A chain that shares a 1-cycle
with the main path is part of the root; a chain that floats is one vertex, brought by exactly one loop.  Every finish
reached from a stored one by flips is built as a string and checked, and one string is written for each new class
(a string and its mirror image, renamed, are one class).

`RingRoot` is the same for the strings of `data/crossed_loops/strings_n7.jsonl`: the two loops that meet the main
path twice belong to the root, the flips move the ordinary loops only.
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
for p in (HERE.parents[1], HERE, HERE.parent / "cross_finish", HERE.parent / "mirror_finish",
          HERE.parent / "sat_finish"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import parts                                                  # noqa: E402
from flips import all_flips                                   # noqa: E402
from superperm.corpus import canonical                        # noqa: E402
from superperm.routes import lay, tables                      # noqa: E402


class Root:
    """A main path with closed chains (laid walks) as the root of a tree of loops."""

    def __init__(self, text: str, walks=(), n: int = 7):
        t = tables(n)
        kM = lay(text, n, 0)
        self.n, self.text, self.walks = n, text, list(walks)
        self.members = [tuple(int(c) for c in row) for row in t.tc_cycles]
        self.on, self.floats, self.group = set(int(c) for c in kM.cycles), [], {}
        for k in self.walks:
            cyc = set(int(c) for c in k.cycles)
            if cyc & self.on:
                self.on |= cyc
            else:
                for c in cyc:
                    self.group[c] = len(self.floats)
                self.floats.append(cyc)
        self.n_cycles = t.n_cycles
        ex = list(parts.exits_of(kM))
        for k in self.walks:
            ex += parts.exits_of(k)
        self.barred = set(int(q) for q in np.unique(t.tc[np.array(ex)]))   # no loop may use these 2-cycles

    def tree(self, loops) -> dict | None:
        """{loop: the 1-cycle it hangs from}, or None if the loops do not bring every 1-cycle once as a tree"""
        loops = set(loops)
        if loops & self.barred:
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
                    if x == c:
                        continue
                    if x in present:                          # two 1-cycles of one floating chain
                        return None
                    for y in (self.floats[self.group[x]] if x in self.group else (x,)):
                        present.add(y)
                        frontier.append(y)
        return hang if len(hang) == len(loops) and len(present) == self.n_cycles else None

    def string(self, loops) -> str | None:
        return parts.build(self.text, self.walks, sorted(int(q) for q in loops), self.n)


class RingRoot(Root):
    """A main path with loops that meet it more than once (they belong to the root)."""

    def __init__(self, text: str, special, n: int = 7):
        super().__init__(text, (), n)
        t = tables(n)
        self.special = [int(q) for q in special]
        for q in self.special:
            self.on |= set(int(c) for c in t.tc_cycles[q])
        self.barred |= set(self.special)

    def string(self, loops) -> str | None:
        return parts.build(self.text, [], sorted(int(q) for q in loops) + self.special, self.n)


def flips_of(P: Root, T: dict) -> list[tuple[frozenset, frozenset]]:
    """the flips that apply to a finish (T: loop -> the 1-cycle it hangs from) and leave a tree"""
    items, found, seen = set(T.items()), [], set()
    index = all_flips(P.n)
    for item in items:
        for out, into in index.get(item, ()):
            if out in seen or not out <= items:
                continue
            seen.add(out)
            g = (set(T) - {q for q, _ in out}) | {q for q, _ in into}
            if P.tree(g) is not None:
                found.append((out, into))
    return found


def close_flips(P: Root, finish, cap: int = 20000) -> dict:
    """every finish reached from the given one by flips alone -> {frozenset of loops: tree}"""
    T = P.tree(finish)
    if T is None:
        raise ValueError("the finish is not a tree on this root")
    trees = {frozenset(int(q) for q in finish): T}
    queue = collections.deque(trees)
    while queue and len(trees) < cap:
        f = queue.popleft()
        for out, into in flips_of(P, trees[f]):
            g = frozenset((f - {q for q, _ in out}) | {q for q, _ in into})
            if g not in trees:
                trees[g] = P.tree(g)
                queue.append(g)
    return trees


def chain_root(rec: dict) -> Root:
    CH = parts.Chains(rec["chain"])
    return Root(rec["main_path"], [CH.items[CH.by_start[x]][2] for x in rec["chain_starts"]])


def relatives(recs, cap: int = 20000):
    """-> (one line a stored string: finishes after flips, new strings; one record a new class)"""
    classes = {canonical(r["string"]) for r in recs}
    seen = {r["string"] for r in recs}
    tally, out = [], []
    for i, r in enumerate(recs):
        P = chain_root(r)
        trees = close_flips(P, r["loops"], cap)
        new = 0
        for f in sorted(trees, key=sorted):
            w = P.string(f)
            if w is None:
                raise ValueError("a flip gave a finish that is not one walk")
            new += w not in seen
            seen.add(w)
            if canonical(w) not in classes:
                classes.add(canonical(w))
                out.append(dict(length=len(w), main_path=r["main_path"], rows=r["rows"], value=r["value"],
                                chain=r["chain"], kind=r["kind"], chain_starts=r["chain_starts"], loops=sorted(f),
                                T=r["T"], flipped_from=i, loops_changed=len(f - set(r["loops"])), string=w))
        tally.append(dict(stored=i, main_path=r["main_path"], kind=r["kind"], chain_starts=r["chain_starts"],
                          finishes=len(trees), new_strings=new))
    return tally, out


if __name__ == "__main__":
    cap = int(sys.argv[3]) if len(sys.argv) > 3 else 20000
    recs = [json.loads(x) for x in open(sys.argv[1])]
    tally, out = relatives(recs, cap)
    for line in tally:
        print(line, flush=True)
    with open(sys.argv[2], "w") as fh:
        for d in out:
            fh.write(json.dumps(d) + "\n")
    print(len(out), "new classes")
