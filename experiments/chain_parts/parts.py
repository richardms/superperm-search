"""Closed chains of rows in place of loops (issue 112).

A loop is a whole 2-cycle hung on the main path: the walk leaves a 1-cycle, goes round the other five 1-cycles of
the 2-cycle and comes back at the next permutation of the 1-cycle it left.  Any closed chain of rows (a walk of rows
and joins that comes back to its first permutation) can stand in the same place.  With

    value = 1-cycles - (n - 2) * (rows + letters of joins beyond three)

a closed chain of value V in place of a loop changes the total by V - (n - 1), so for n = 7

    T = value(main path) + sum over the chains of (V - 6),        length = 5908 - T / 5.

The whole 3-cycle `66666` has V = 5 (it costs 1), `4666` four times has V = 8 (it gains 2).

A chain may TOUCH the rest in one 1-cycle (it is then left from another permutation of that 1-cycle than the main
path leaves it from), or FLOAT: tied to the rest by loops only.  For the finish a floating chain is one vertex: a
loop may hold at most one of its 1-cycles, and exactly one loop brings it.  With the vertices numbered that way the
finishers we have (`mirror.search_pairs`, which is the search of `forest.settle` on any set, and the SAT finisher)
work unchanged.  `pair_problem` does the same for finishes that a symmetry of order two maps to themselves.
"""
from __future__ import annotations

import itertools
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in (ROOT, HERE.parent / "mirror_finish", HERE.parent / "sat_finish"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from superperm.evaluator import is_superpermutation            # noqa: E402
from superperm.kernel import tables                            # noqa: E402
from superperm.routes import _perm, join_table, lay, mirror, route_to_string  # noqa: E402
from mirror import search_pairs                                # noqa: E402


def exits_of(k) -> list[int]:
    """the permutations a laid walk leaves its 1-cycles from (the last one too: a closed chain leaves it by a join)"""
    return [*k.exits2, *k.joins.keys(), k.end]


class Chains:
    """Every placement of a closed chain given as a text whose last join (back to the start) is 321.

    items[i] = (1-cycles, exit permutations, laid walk); mask[i] = its 1-cycles as flags; tcs[i] = the 2-cycles its
    exits belong to (no loop may use them); walks[mask bytes] = the placements on that set of 1-cycles (a whole
    3-cycle has two: its 30 1-cycles can be walked as five rows of six in two ways).  `mirrored` adds the placements
    of the mirror image of the text after those of the text; nothing is added when the mirror image is a turn of
    the text itself (the 16-row chain, the whole 3-cycle)."""

    def __init__(self, text: str, n: int = 7, mirrored: bool = False):
        self.text, self.n = text, n
        t = tables(n)
        found = {}
        for tx in (text, mirror(text)) if mirrored else (text,):
            for s in range(t.n_perms):
                k = lay(tx, n, s)
                if k is None or not k.closes:
                    continue
                ex = exits_of(k)
                found.setdefault(frozenset(ex), (np.array(sorted(k.cycles)), np.array(sorted(ex)), k))
        self.items = list(found.values())
        if not self.items:
            raise ValueError("not a closed chain: " + text)
        self.mask = np.zeros((len(self.items), t.n_cycles), bool)
        for i, (cyc, ex, k) in enumerate(self.items):
            self.mask[i, cyc] = True
        self.exits = np.array([ex for cyc, ex, k in self.items])
        k = self.items[0][2]
        self.rows = len(k.rows)
        self.value = int(k.score)
        self.tcs = [frozenset(int(q) for q in np.unique(t.tc[ex])) for cyc, ex, k in self.items]
        self.walks: dict[bytes, list[int]] = {}
        for i, m in enumerate(self.mask):
            self.walks.setdefault(m.tobytes(), []).append(i)
        # In a mirrored catalogue a start may identify two distinct walks.
        self.by_start = {}
        self.ambiguous = {}
        for i, (_, _, walk) in enumerate(self.items):
            start = int(walk.start)
            if start in self.by_start:
                self.ambiguous[start] = (self.by_start.pop(start), i)
            else:
                self.by_start[start] = i

    def reference(self, i):
        """Keep scalar starts when unique. Otherwise distinguish original (0) and mirror (1)."""
        start = int(self.items[i][2].start)
        if start in self.ambiguous:
            return [start, self.ambiguous[start].index(i)]
        return start

    def resolve(self, ref):
        if isinstance(ref, list):
            start, side = ref
            if side not in (0, 1):
                raise ValueError("invalid chain orientation")
            return self.ambiguous[start][side]
        if ref in self.ambiguous:
            raise ValueError(f"ambiguous chain start {ref}, regenerate the pairs file with orientations")
        return self.by_start[ref]


def touching(kM, CH: Chains) -> np.ndarray:
    """placements that share exactly one 1-cycle with the laid main path and leave it from another permutation"""
    t = tables(CH.n)
    P = np.zeros(t.n_cycles, bool)
    P[kM.cycles] = True
    is_exit = np.zeros(t.n_perms, bool)
    is_exit[exits_of(kM)] = True
    return np.flatnonzero((CH.mask[:, P].sum(axis=1) == 1) & ~is_exit[CH.exits].any(axis=1))


def floating(kM, CH: Chains) -> np.ndarray:
    """placements that do not meet the laid main path"""
    t = tables(CH.n)
    P = np.zeros(t.n_cycles, bool)
    P[kM.cycles] = True
    return np.flatnonzero(CH.mask[:, P].sum(axis=1) == 0)


def tree_problem(kM, touch=(), floats=(), n: int = 7):
    """The finish problem of a main path with closed chains.  touch, floats: items of `Chains`.
    -> (loops as rows of vertex numbers, their 2-cycle numbers, on) or None when the first test fails (a vertex
    that no loop can bring, or a count that is no multiple of n - 2)."""
    t = tables(n)
    root = np.zeros(t.n_cycles, bool)
    root[kM.cycles] = True
    ex = list(exits_of(kM))
    for cyc, e, k in touch:
        if root[cyc].sum() != 1:
            raise ValueError("a touching chain must share exactly one 1-cycle with the rest")
        root[cyc] = True
        ex += exits_of(k)
    fl = np.zeros(t.n_cycles, bool)
    for cyc, e, k in floats:
        if root[cyc].any() or fl[cyc].any():
            raise ValueError("a floating chain must not meet the rest")
        fl[cyc] = True
        ex += exits_of(k)
    if len(set(ex)) != len(ex):
        raise ValueError("two parts leave a 1-cycle from the same permutation")
    plain = np.flatnonzero(~fl)
    vid = np.full(t.n_cycles, -1, np.int64)
    vid[plain] = np.arange(len(plain))
    for j, (cyc, e, k) in enumerate(floats):
        vid[cyc] = len(plain) + j
    on = np.zeros(len(plain) + len(floats), bool)
    on[vid[root]] = True
    rows = vid[t.tc_cycles]
    srt = np.sort(rows, axis=1)
    ok = (srt[:, 1:] != srt[:, :-1]).all(axis=1) & (on[rows].sum(axis=1) <= 1)
    ok[np.unique(t.tc[np.array(ex)])] = False
    use = np.flatnonzero(ok)
    cover = np.zeros(len(on), bool)
    cover[rows[use].ravel()] = True
    if not cover[~on].all() or (len(on) - int(on.sum())) % (n - 2):
        return None
    return rows[use].astype(np.int32), use, on


def build(text: str, chains, loops, n: int = 7, start: int = 0):
    """The string of a main path (laid from `start`) with closed chains (laid walks) and loops, or None if the
    walk does not pass every permutation once."""
    t = tables(n)
    kM = lay(text, n, start)
    nxt = t.w1.copy()
    for q in loops:
        nxt[t.tc_exits[q]] = t.w2[t.tc_exits[q]]
    j321 = join_table(n, "321")
    for k in [kM, *chains]:
        nxt[k.exits2] = t.w2[k.exits2]
        for a, b in k.joins.items():
            nxt[a] = b
        if k is not kM:
            nxt[k.end] = int(j321[k.end])
    route, seen, cur = [], np.zeros(t.n_perms, bool), kM.start
    while not seen[cur]:
        seen[cur] = True
        route.append(cur)
        if cur == kM.end:
            break
        cur = int(nxt[cur])
    if len(route) != t.n_perms:
        return None
    s = route_to_string(np.array(route), n)
    return s if is_superpermutation(s, n) else None


def decide(hm, on, cap: float, sat_seconds: float = 0.0, seeds: int = 1):
    """-> (result, chosen rows of hm, tool, steps): the search up to `cap` steps in `seeds` random orders, then the
    SAT finisher for `sat_seconds` if it is still open."""
    res, chosen, steps = "open", None, 0
    for seed in range(seeds):
        res, chosen, nd = search_pairs(hm, on, int(cap), seed)
        steps += int(nd)
        if res != "open":
            return res, chosen, "search", steps
    if sat_seconds > 0:
        from satfin import sat_finish
        s = sat_finish(hm, on, sat_seconds)
        return s["result"], s.get("chosen"), "sat", steps
    return res, chosen, "search", steps


# ---------------------------------------------------------------------------------------------------------------
# symmetries of the permutation graph, and finishes that a symmetry of order two maps to themselves

_actions: dict[int, tuple] = {}


def actions(n: int = 7):
    """-> (G, rev, on1): symmetry number k renames the symbols by G[k] (and reverses every permutation if rev[k]);
    on1[k] is its map on 1-cycles."""
    if n not in _actions:
        t = tables(n)
        perms, place, index = _perm(n)
        lo = int(perms.min())
        G, rev, on1 = [], [], []
        for g in itertools.permutations(range(n)):
            p = np.zeros(n + lo, np.int64)
            p[lo:] = np.array(g) + lo
            for r in (0, 1):
                ph = index[p[perms[:, ::-1] if r else perms] @ place]
                s1 = np.zeros(t.n_cycles, np.int64)
                s1[t.cyc] = t.cyc[ph]
                G.append(g)
                rev.append(r)
                on1.append(s1)
        _actions[n] = (np.array(G), np.array(rev), np.array(on1))
    return _actions[n]


def on2(s1, n: int = 7) -> np.ndarray:
    """the map on 2-cycles that goes with a map on 1-cycles"""
    t = tables(n)
    key = {tuple(sorted(int(c) for c in row)): q for q, row in enumerate(t.tc_cycles)}
    return np.array([key[tuple(sorted(int(s1[c]) for c in row))] for row in t.tc_cycles], np.int64)


def stabiliser(mask, n: int = 7, only=None) -> np.ndarray:
    """numbers of the symmetries (all, or those in `only`) that map this set of 1-cycles onto itself"""
    G, rev, on1 = actions(n)
    idx = np.arange(len(G)) if only is None else np.asarray(only)
    return idx[(mask[on1[idx]] == mask[None, :]).all(axis=1)]


def involutions(n: int = 7) -> np.ndarray:
    """the symmetries of order two that keep no 1-cycle in place"""
    G, rev, on1 = actions(n)
    ar = np.arange(on1.shape[1])
    return np.array([k for k in range(len(G)) if (on1[k][on1[k]] == ar).all() and not (on1[k] == ar).any()])


def name_of(k: int, n: int = 7) -> str:
    G, rev, on1 = actions(n)
    return "".join(str(v + 1) for v in G[k]) + ("r" if rev[k] else "")


def chain_pairs(CH: Chains, R, is_exit, s1, s2):
    """Pairs of placements (b, its image under the symmetry) beside the set of 1-cycles R that the symmetry maps to
    itself: the two do not meet each other, and both float or both touch R in one 1-cycle (leaving it from a
    permutation that is no exit of R).  -> [(CH, b, b2, 'floating' | 'touching')]"""
    meet = CH.mask[:, R].sum(axis=1)
    out = []
    for b in np.flatnonzero(meet <= 1):
        img = np.zeros(len(R), bool)
        img[s1[CH.mask[b]]] = True
        if (CH.mask[b] & img).any():
            continue
        want = frozenset(int(q) for q in s2[sorted(CH.tcs[b])])
        for b2 in CH.walks.get(img.tobytes(), []):
            if b2 <= b or CH.tcs[b2] != want:          # the walk of the image that uses the images of the rows
                continue
            if meet[b] == 1 and (is_exit[CH.exits[b]].any() or is_exit[CH.exits[b2]].any()):
                continue
            out.append((CH, int(b), int(b2), "floating" if meet[b] == 0 else "touching"))
    return out


def pair_problem(k_root, s1, s2, chosen, n: int = 7):
    """The finish problem in pairs: `k_root` is a laid walk that the symmetry (s1 on 1-cycles, s2 on 2-cycles, of
    order two, no 1-cycle kept in place) maps to itself; `chosen` are pairs from `chain_pairs`.  Vertices are the
    pairs of 1-cycles, and one more for every floating pair of chains; a row stands for a loop and its image.
    -> (rows, 2-cycle numbers, on), or 'first' / 'count' when the first test or the count fails, or None when the
    chains do not fit together."""
    t = tables(n)
    R = np.zeros(t.n_cycles, bool)
    R[k_root.cycles] = True
    pair = np.full(t.n_cycles, -1, np.int64)
    count = 0
    for c in range(t.n_cycles):
        if pair[c] < 0:
            pair[c] = pair[s1[c]] = count
            count += 1
    nv = count + len(chosen)
    vid = pair.copy()
    on = np.zeros(nv, bool)
    on[pair[R]] = True
    ex = list(exits_of(k_root))
    used = R.copy()
    for j, (CH, b, b2, kind) in enumerate(chosen):
        chain = CH.mask[b] | CH.mask[b2]
        if (used & chain).sum() != (2 if kind == "touching" else 0):
            return None
        used |= chain
        on[pair[chain]] = True                 # floating: these pair numbers fall out of use
        if kind == "floating":
            vid[chain] = count + j
        else:
            on[count + j] = True               # not used
        ex += exits_of(CH.items[b][2]) + exits_of(CH.items[b2][2])
    if len(set(ex)) != len(ex):
        return None
    forb = np.zeros(len(t.tc_cycles), bool)
    forb[np.unique(t.tc[np.array(ex)])] = True
    if not (forb[s2] == forb).all():
        return None
    rows = vid[t.tc_cycles]
    srt = np.sort(rows, axis=1)
    ok = (srt[:, 1:] != srt[:, :-1]).all(axis=1) & ~forb & (s2 > np.arange(len(s2))) & (on[rows].sum(axis=1) <= 1)
    use = np.flatnonzero(ok)
    cover = np.zeros(nv, bool)
    cover[rows[use].ravel()] = True
    if (nv - int(on.sum())) % (n - 2):
        return "count"
    if not cover[~on].all():
        return "first"
    return rows[use].astype(np.int32), use, on


def lift(use, s2, chosen_rows) -> list[int]:
    """the loops of a finish found in pairs"""
    return sorted([int(use[o]) for o in chosen_rows] + [int(s2[use[o]]) for o in chosen_rows])
