"""Finish a main path with loops and whole 3-cycles together (SAT), no symmetry asked.

    python experiments/mixed_finish/mixed.py ROUTE THREES [SECONDS 60]

A finish hangs closed walks on the main path until every 1-cycle is reached: loops (whole 2-cycles, 6 1-cycles each,
free) and here also whole 3-cycles (five rows of 6, `66666`, 30 1-cycles, each costs 1).  Every hung part meets what
is already there in exactly one 1-cycle, so the parts form a tree with the main path as its root.  A main path of
value K with b whole 3-cycles gives T = K - b and a string of 5,908 - T/5 letters.  Counting 1-cycles, b and K leave
the same rest when divided by 5: K = 16 needs one 3-cycle for 5,905, K = 17 two, and so on.

The model is that of experiments/sat_finish/satfin.py with one more kind of part.
  - A loop with the 1-cycle it hangs from is an option (one variable); it brings the loop's other 1-cycles.
  - A whole 3-cycle P has a variable "used", one "hangs from c" for each of its 1-cycles c (only the shared 1-cycle if
    it touches the main path), and "brings c" = used and not hanging from c.
  - Every 1-cycle off the path is brought exactly once; exactly THREES of the 3-cycles are used; two parts with more
    than one 1-cycle in common exclude each other.
  - The tree condition is added when an answer has a ring, as in satfin.py.
A set of 30 1-cycles can be walked in two ways that leave each of its 1-cycles from different permutations, so next to
one other part one of the two always fits; the walks are chosen when the string is built, and an answer for which no
choice fits is excluded and the search goes on (it is counted; none has been seen).

"dead" is a proof that no set of loops with THREES whole 3-cycles finishes the main path.
Needs PySAT, as satfin.py does.

From Python, `others` = closed chains already laid next to the main path (or next to another closed chain cut open,
experiments/chain_parts/clusters.py).  Walks that share a 1-cycle are one part; every part but the first is then one
vertex of the model, which a loop or a 3-cycle has to bring like a 1-cycle.
"""
from __future__ import annotations

import itertools
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
for d in (ROOT, ROOT / "experiments" / "sat_finish", ROOT / "experiments" / "chain_parts"):
    sys.path.insert(0, str(d))

import parts  # noqa: E402
import satfin  # noqa: E402
from superperm.kernel import tables  # noqa: E402
from superperm.routes import lay  # noqa: E402

_POOL: dict = {}


def pool(n: int = 7):
    """The whole 3-cycles as parts.Chains (each set of 1-cycles once): (chains, [placements of each set], masks)."""
    if n not in _POOL:
        ch = parts.Chains(str(n - 1) * (n - 2), n)
        sets = list(ch.walks.values())
        _POOL[n] = ch, sets, np.array([ch.mask[w[0]] for w in sets])
    return _POOL[n]


def vertices(kM, others=(), n: int = 7):
    """The vertices of the model: vid[1-cycle] = its vertex (the 1-cycle itself when there are no others), on[vertex]:
    on the part of kM; and the permutations that all the walks leave their 1-cycles from.  ValueError when two walks
    share more than one 1-cycle, form a ring or leave a 1-cycle from the same permutation."""
    t = tables(n)
    owner, walks = np.full(t.n_cycles, -1, np.int64), [kM, *others]
    for i, k in enumerate(walks):
        cycles = np.array(k.cycles)
        met = owner[cycles][owner[cycles] >= 0]
        if len(set(met.tolist())) != len(met):
            raise ValueError("two walks share more than one 1-cycle, or the walks form a ring")
        name = int(met.min()) if len(met) else i
        for o in met:
            owner[owner == o] = name
        owner[cycles] = name
    out = [x for k in walks for x in parts.exits_of(k)]
    if len(set(out)) != len(out):
        raise ValueError("two walks leave a 1-cycle from the same permutation")
    single = np.flatnonzero(owner <= 0)                        # off every walk, or on the part of kM
    vid = np.full(t.n_cycles, -1, np.int64)
    vid[single] = np.arange(len(single))
    rest = sorted(set(owner[owner > 0].tolist()))
    for j, o in enumerate(rest):
        vid[owner == o] = len(single) + j
    on = np.zeros(len(single) + len(rest), bool)
    on[vid[owner == 0]] = True
    return vid, on, set(out)


def usable(kM, n: int = 7, others=()):
    """-> (loops as rows of vertices, their 2-cycle numbers, on, usable 3-cycles as indices into the sets of `pool`,
    the vertices of each)."""
    t = tables(n)
    vid, on, out = vertices(kM, others, n)
    rows = vid[t.tc_cycles]
    srt = np.sort(rows, axis=1)
    ok = (srt[:, 1:] != srt[:, :-1]).all(axis=1) & (on[rows].sum(axis=1) <= 1)
    ok[np.unique(t.tc[np.array(sorted(out))])] = False
    use = np.flatnonzero(ok)
    ch, sets, masks = pool(n)
    walked = np.zeros(t.n_cycles, bool)
    for k in (kM, *others):
        walked[k.cycles] = True
    three, members = [], []
    for i, m in enumerate(masks):
        v = vid[m]
        if on[v].sum() > 1 or len(set(v.tolist())) < len(v):
            continue
        if not walked[m].any() or any(not out & set(ch.items[w][1].tolist()) for w in sets[i]):
            three.append(i)
            members.append(v.tolist())
    return rows[use].astype(np.int64), use, on, three, members


class Model:
    """The clauses.  Variables 1.. are the loop options; `used[j]`, `hang[j][c]` those of the j-th usable 3-cycle."""

    def __init__(self, hm, on, members, count: int):
        self.on, self.members = on, members
        self.loop_hang, self.loop_brings, self.who = satfin.options(hm, on)
        top = len(self.loop_hang)
        self.loops = top
        self.cls = cls = []
        self.lists = [[] for _ in range(len(on))]              # literals that bring a 1-cycle
        for o, row in enumerate(self.loop_brings):
            for c in row:
                self.lists[c].append(o + 1)
        self.used, self.hang = [], []
        for m in members:
            top += 1
            used = top
            at = [c for c in m if on[c]]
            hang = {}
            if at:
                hang[at[0]] = used
                for c in m:
                    if c != at[0]:
                        self.lists[c].append(used)
            else:
                for c in m:
                    top += 2
                    hang[c], brings = top - 1, top
                    cls += [[-hang[c], used], [-brings, used], [-brings, -hang[c]], [-used, hang[c], brings]]
                    self.lists[c].append(brings)
                cls.append([-used] + list(hang.values()))
                cls += [[-a, -b] for a, b in itertools.combinations(hang.values(), 2)]
            self.used.append(used)
            self.hang.append(hang)
        self.possible = all(self.lists[c] for c in np.flatnonzero(~on)) and len(members) >= count
        if not self.possible:
            return
        seen = set()
        for c in np.flatnonzero(~on):
            cls.append(list(self.lists[c]))
            for a, b in itertools.combinations(self.lists[c], 2):
                if (a, b) not in seen:
                    seen.add((a, b))
                    cls.append([-a, -b])
        inside = [set(b) for b in self.loop_brings]
        for o in range(self.loops):                            # two loops that would hang on each other
            if not on[self.loop_hang[o]]:
                for v in self.lists[self.loop_hang[o]]:
                    if self.loops >= v > o + 1 and self.loop_hang[v - 1] in inside[o]:
                        cls.append([-(o + 1), -v])
        sets = [set(m) for m in members]
        for i, a in enumerate(sets):
            for j in range(i + 1, len(sets)):
                if len(a & sets[j]) > 1:
                    cls.append([-self.used[i], -self.used[j]])
            for o in range(self.loops):
                if len(a & inside[o]) + (self.loop_hang[o] in a) > 1:
                    cls.append([-self.used[i], -(o + 1)])
        if count == 0:
            cls += [[-u] for u in self.used]
        elif count == len(self.used):
            cls += [[u] for u in self.used]
        else:
            from pysat.card import CardEnc, EncType
            enc = CardEnc.equals(lits=self.used, bound=count, top_id=top, encoding=EncType.seqcounter)
            cls += enc.clauses
            top = max(top, enc.nv)
        self.top = top

    def read(self, model):
        """-> (chosen loop options, [(j, the 1-cycle it hangs from)] for the chosen 3-cycles)."""
        true = set(v for v in model if v > 0)
        loops = [o for o in range(self.loops) if o + 1 in true]
        threes = [(j, next(c for c, v in self.hang[j].items() if v in true))
                  for j, u in enumerate(self.used) if u in true]
        return loops, threes

    def cut(self, U):
        """The clause for a set U that an answer leaves cut off: some part that brings a member of U hangs outside."""
        inside, out = set(U), set()
        for c in U:
            for v in self.lists[c]:
                if v <= self.loops and self.loop_hang[v - 1] not in inside:
                    out.add(v)
        for j, m in enumerate(self.members):
            if inside.intersection(m):
                out.update(v for c, v in self.hang[j].items() if c not in inside)
        return sorted(out)


def solve(kM, count: int, seconds: float = 60.0, n: int = 7, name: str = "cadical195", chunk: int = 50_000,
          assume=(), check=None, others=()) -> dict:
    """Finish the laid main path kM (with the closed chains `others` beside it) with loops and exactly `count` whole
    3-cycles.
    -> dict(result "works" | "dead" | "open", threes = usable 3-cycles, ...); for "works" the 2-cycle numbers of the
    loops and the sets of `pool` used.  check(loops, sets) -> False sends an answer back."""
    from pysat.solvers import Solver
    t0 = time.time()
    hm, use, on, three, members = usable(kM, n, others)
    info = dict(threes=len(three), loops_usable=len(hm))
    done = lambda res, **kw: dict(result=res, **info, seconds=round(time.time() - t0, 2), **kw)  # noqa: E731
    big = (n - 1) * (n - 2)                                   # 1-cycles of a whole 3-cycle
    left = int((~on).sum()) - count * (big - 1)
    if left < 0 or left % (n - 2):
        return done("dead", why="count", solves=0, cuts=0, conflicts=0)
    M = Model(hm, on, members, count)
    if not M.possible:
        return done("dead", why="first test", solves=0, cuts=0, conflicts=0)
    s = Solver(name=name, bootstrap_with=M.cls)
    solves = cuts = sent_back = 0
    try:
        while True:
            while True:
                s.conf_budget(chunk)
                r = s.solve_limited(assumptions=list(assume))
                if r is not None or time.time() - t0 > seconds:
                    break
            solves += 1
            stat = dict(solves=solves, cuts=cuts, conflicts=s.accum_stats().get("conflicts", 0))
            if sent_back:
                stat["sent_back"] = sent_back
            if r is None:
                return done("open", **stat)
            if r is False:
                return done("dead", why="search", **stat)
            loops, threes = M.read(s.get_model())
            hang = [M.loop_hang[o] for o in loops] + [c for _, c in threes]
            brings = [M.loop_brings[o] for o in loops] + [[x for x in members[j] if x != c] for j, c in threes]
            cut_off = satfin.rings(range(len(hang)), hang, brings, on)
            if cut_off:
                for U in cut_off:
                    s.add_clause(M.cut(U))
                    cuts += 1
                continue
            two = sorted(int(use[M.who[o]]) for o in loops)
            chosen = [int(three[j]) for j, _ in threes]
            if check is not None and not check(two, chosen):
                s.add_clause([-(o + 1) for o in loops] + [-M.used[j] for j, _ in threes])
                sent_back += 1
                continue
            return done("works", loops=two, sets=chosen, **stat)
    finally:
        s.delete()


def walks_that_fit(kM, sets_used, n: int = 7, others=()):
    """The ways to walk the chosen 3-cycles so that no two parts leave a 1-cycle from the same permutation."""
    ch, sets, _ = pool(n)
    base = {x for k in (kM, *others) for x in parts.exits_of(k)}
    for pick in itertools.product(*[sets[i] for i in sets_used]):
        out, good = set(base), True
        for w in pick:
            e = set(ch.items[w][1].tolist())
            if out & e:
                good = False
                break
            out |= e
        if good:
            yield [ch.items[w][2] for w in pick]


def finish(text: str, count: int, seconds: float = 60.0, n: int = 7, start: int = 0, others=()) -> dict:
    """`solve` for a main path given as text; for "works" also the checked string."""
    kM = lay(text, n, start)
    found = {}

    def check(loops, sets_used):
        for walks in walks_that_fit(kM, sets_used, n, others):
            s = parts.build(text, [*others, *walks], loops, n, start)
            if s is not None:
                found.update(string=s, walks=[int(k.start) for k in walks])
                return True
        return False

    r = solve(kM, count, seconds, n, check=check, others=others)
    r = dict(route=text, value=int(kM.score), count=count, **r)
    if r["result"] == "works":
        r.update(found, length=len(found["string"]))
    return r


if __name__ == "__main__":
    r = finish(sys.argv[1], int(sys.argv[2]), float(sys.argv[3]) if len(sys.argv) > 3 else 60.0)
    print(json.dumps(r))
