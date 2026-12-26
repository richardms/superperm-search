"""Checks for exchange.md: piece words, valid windows and the exchange rule.

Python 3.10+, standard library only, assertions enabled. From the repository root:

    python docs/n7_restrictions/exchange_check.py           # everything, about a minute
    python docs/n7_restrictions/exchange_check.py --quick   # the small version used by the tests

The printed lines are numbered 1 to 6.

1 to 3  Exhaustive checks of the local facts: the charge as a window distance (Lemmas 1 to 3
        of the note), the windows inside every join (section 6), the slides (section 7) and
        the twin row steps (section 5).
4       Random tree-shaped orders. Every move used in the proofs is replayed on them: the
        exchange (Lemma A), the splice (Lemma B) and the twin merge (Lemma 5).
5       The known strings under data/: all are trees, and every exchange is tried.
6       The three tables of the report: every count quoted in section 8 of the note.

Nothing here replays the report's own searches.
"""
import csv
import random
import sys
from collections import Counter, defaultdict, deque
from itertools import combinations, permutations
from math import factorial
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent.parent / "data"
START = "1234567"
ALL = ["".join(p) for p in permutations(START)]
if not __debug__:
    raise RuntimeError("Run with assertions enabled")


# ---------------------------------------------------------------------------
# Permutations, shifts and the charge
# ---------------------------------------------------------------------------

def rot(p):
    """R of the report: rotate one place to the left."""
    return p[1:] + p[0]


def unrot(p):
    return p[-1] + p[:-1]


def row_step(p):
    """abcdefg -> acdefgb: the step inside a row."""
    return p[0] + p[2:] + p[1]


def canon(p):
    """The rotation class of p, named by its rotation that starts with the least letter."""
    i = p.index(min(p))
    return p[i:] + p[:i]


def shift(p, q):
    """w(p, q): least k >= 1 such that the last n-k letters of p start q."""
    n = len(p)
    for k in range(1, n + 1):
        if p[k:] == q[:n - k]:
            return k
    raise AssertionError


def dist(p, q):
    """D(p, q) of the report, computed as a window distance: drop the first letter of both
    permutations; D is the least d such that the last n-1-d letters of the first tail start
    the second tail."""
    tp, tq = p[1:], q[1:]
    m = len(tp)
    for d in range(m + 1):
        if tp[d:] == tq[:m - d]:
            return d
    raise AssertionError


def from_tail(t, letters=START):
    """The permutation whose tail (all letters but the first) is t."""
    missing = [c for c in letters if c not in t]
    assert len(missing) == 1
    return missing[0] + t


def jump(p, code):
    """Next mark after a join, in the report's code: drop len(code) letters, append the
    letters number code[0], code[1], ... of p, then rotate right once."""
    s = p[len(code):] + "".join(p[int(i) - 1] for i in code)
    return unrot(s)


def code_of(p, q):
    """Code of the arc from mark p to mark q ('21' is a row step, '12' a rotation)."""
    t = rot(q)
    k = shift(p, t)
    return "".join(str(p.index(c) + 1) for c in t[len(p) - k:])


def successors(p, d):
    """All permutations q whose tail is the tail of p moved d letters to the right."""
    t = p[1:]
    pool = p[0] + t[:d]
    return [from_tail(t[d:] + "".join(e), sorted(p)) for e in permutations(pool, d)]


def circle(p):
    """The six permutations of the insertion circle through p, in row order."""
    out = [p]
    for _ in range(5):
        out.append(row_step(out[-1]))
    return out


def complete_piece(p):
    """Five full rows joined by 321, starting at mark p."""
    marks = []
    for _ in range(5):
        row = circle(p)
        marks += row
        p = jump(row[-1], "321")
    assert p == marks[0] and len({canon(m) for m in marks}) == 30
    return marks


# ---------------------------------------------------------------------------
# 1. The charge is a window distance, and short steps add exactly
# ---------------------------------------------------------------------------

def check_distance(sample=200_000):
    # Lemma 1: D(p, q) = w(p, Rq) - 1. Both sides are unchanged by renaming the letters,
    # so p = START is enough.
    for q in ALL:
        assert dist(START, q) == shift(START, rot(q)) - 1
    assert all((dist(START, q) == 0) == (q == START) for q in ALL)
    # Lemma 2: if D(p, q) + D(q, z) <= 5 then D(p, z) is exactly the sum.
    triples = 0
    for d1 in range(1, 5):
        for q in successors(START, d1):
            assert dist(START, q) == d1
            for d2 in range(1, 6 - d1):
                for z in successors(q, d2):
                    assert dist(q, z) == d2 and dist(START, z) == d1 + d2
                    triples += 1
    # The triangle inequality in general, on a random sample.
    rng = random.Random(13)
    for _ in range(sample):
        q, z = rng.choice(ALL), rng.choice(ALL)
        assert dist(START, z) <= dist(START, q) + dist(q, z)
    # D = 1 means a row step or a rotation, nothing else.
    assert sorted(q for q in ALL if dist(START, q) == 1) == sorted([row_step(START), rot(START)])
    print(f"1. Charge: D = w - 1 for all 5,040 targets; {triples:,} two-step paths of at most "
          f"five letters add exactly; triangle inequality on {sample:,} random triples")


# ---------------------------------------------------------------------------
# 2. Which joins contain valid windows
# ---------------------------------------------------------------------------

def windows_inside(a, b):
    """Valid windows strictly between the marks a and b: list of (letters from a, permutation)."""
    d = dist(a, b)
    word = a[1:] + b[1:][len(a) - 1 - d:]
    out = []
    for j in range(1, d):
        t = word[j:j + len(a) - 1]
        if len(set(t)) == len(t):
            out.append((j, from_tail(t, sorted(a))))
    return out


def catalogue(k):
    """For every join code of shift k: the valid windows inside it and where they point."""
    table = {}
    for c in permutations(START[:k]):
        code = "".join(c)
        if code == START[:k]:
            continue
        b = jump(START, code)
        assert dist(START, b) == k - 1 and canon(b) != canon(START)
        entry = []
        for j, p in windows_inside(START, b):
            assert dist(START, p) == j and dist(p, b) == k - 1 - j        # Lemma 3
            where = ("leaves" if canon(p) == canon(START) else
                     "enters" if canon(p) == canon(b) else "third")
            entry.append((j, where, code_of(START, p), code_of(p, b)))
        table[code] = entry
    return table


NO_WINDOW_FOURS = {"3412", "3421", "4123", "4132", "4213", "4231", "4312", "4321"}
THIRD_CLASS_FOURS = {"1342", "2143", "2314", "2341", "2413", "2431", "3142", "3241"}


def check_catalogue():
    three = catalogue(3)
    assert {c: [(j, w) for j, w, _, _ in e] for c, e in three.items()} == {
        "132": [(1, "leaves")], "213": [(1, "enters")], "231": [(1, "third")], "312": [], "321": []}
    assert three["132"][0][2:] == ("12", "21") and three["213"][0][2:] == ("21", "12")
    assert three["231"][0][2:] == ("21", "21")
    four = catalogue(4)
    assert len(four) == 23
    assert {c for c, e in four.items() if not e} == NO_WINDOW_FOURS
    assert {c for c, e in four.items() if any(w == "third" for _, w, _, _ in e)} == THIRD_CLASS_FOURS
    # A four has a window exactly when its code starts with 1 or 2, or has its 4 in the last
    # two places.
    for c, e in four.items():
        assert bool(e) == (c[0] in "12" or "4" in c[2:])
    # The nine fours that are an ordinary join next to a rotation: code 1xyz or xyz4.
    rotational = {c for c, e in four.items() if any(w != "third" for _, w, _, _ in e)}
    assert rotational == {c for c in four if c[0] == "1" or c[3] == "4"} and len(rotational) == 9
    five = catalogue(5)
    kinds = Counter(tuple(sorted({w for _, w, _, _ in e})) for e in five.values())
    assert len(five) == 119 and kinds[()] == 44
    # A five with a third-class window in its middle is two ordinary joins around a one-mark row
    # whose mark is left out. There is one such five for each pair of ordinary joins.
    assert sum(any(j == 2 for j, _, _, _ in e) for e in five.values()) == 35
    middle = [(a, b) for e in five.values() for j, w, a, b in e if j == 2 and w == "third"]
    assert len(middle) == 25 and set(middle) == {(a, b) for a in three for b in three}
    assert five["32541"] == [(2, "third", "321", "321")]
    print("2. Joins: shift 3 has windows in 132, 213, 231; shift 4: 8 codes without a window, "
          "15 with (8 reach a third class); shift 5: 44 of 119 without, 25 are two ordinary joins "
          "around a missing one-mark row")
    return three, four


def check_slides():
    """A mark next to a window of its own class can move there. List what that does to the
    two joins around it (section 7 of the note)."""
    ordinary = ["132", "213", "231", "312", "321"]
    out = {}
    for prev in ["21"] + ordinary:
        before = row_step(START) if prev == "21" else jump(START, prev)
        for code in ["132", "1243", "1324", "1342", "1423", "1432"]:
            b = jump(before, code)
            new = rot(before)
            assert dist(START, new) == dist(START, before) + 1
            out[prev, code, "forward"] = (code_of(START, new), code_of(new, b))
    for nxt in ["21"] + ordinary:
        for code in ["213", "1324", "2134", "2314", "3124", "3214"]:
            b = jump(START, code)
            after = row_step(b) if nxt == "21" else jump(b, nxt)
            new = unrot(b)
            assert dist(new, after) == 1 + dist(b, after)
            out[code, nxt, "back"] = (code_of(START, new), code_of(new, after))
    # the statements quoted in the note
    assert out["21", "132", "forward"] == ("213", "21") and out["213", "21", "back"] == ("21", "132")
    for j in ordinary:
        assert out[j, "132", "forward"] == (j + "4", "21")           # join, one-mark row, 132
        lifted = "1" + "".join(str(int(c) + 1) for c in j)
        assert out["213", j, "back"] == ("21", lifted)               # 213, one-mark row, join
        assert out["21", lifted, "forward"] == ("213", j)            # row step, four 1xyz
        assert out[j + "4", "21", "back"] == (j, "132")              # four xyz4, row step
    print("3. Slides: a one-mark row before 132 (or after 213) is the same string as a four; "
          "the nine fours 1xyz and xyz4 next to a row step are the same string as an ordinary join")


def check_twins():
    """Twin row steps and twin circles (section 5 of the note)."""
    for u in ALL:
        v = row_step(u)
        assert row_step(unrot(v)) == rot(u)                 # the twin step R^-1 v -> R u
        shared = {canon(p) for p in circle(u)} & {canon(p) for p in circle(rot(u))}
        assert shared == {canon(u), canon(v)}
    circles = {}
    for p in ALL:
        c = frozenset(circle(p))
        circles[c] = frozenset(canon(q) for q in c)
    assert len(circles) == 840
    count = Counter(len(a & b) for a, b in combinations(circles.values(), 2))
    assert count == {0: 339780, 1: 10080, 2: 2520}
    # a row of five, a full twin circle, and the ring of ten marks through both: same charge
    a = START
    q1, z2, e2 = row_step(a), rot(a), unrot(row_step(a))
    c1, c2 = circle(row_step(q1)), circle(row_step(z2))
    five, ring = c1[:5], c1[:5] + c2[:5]
    assert five[-1] == a and c2[4] == e2 and len({canon(p) for p in ring}) == 10

    def charge(marks):
        return sum(dist(x, y) for x, y in zip(marks, marks[1:] + marks[:1]))
    assert (charge(five), charge(circle(z2)), charge(ring)) == (6, 6, 12)
    assert Counter(code_of(x, y) for x, y in zip(ring, ring[1:] + ring[:1])) == {"21": 8, "132": 2}
    print("   Twins: every row step has a twin; 2,520 pairs of insertion circles share two "
          "classes, 10,080 share one")


# ---------------------------------------------------------------------------
# Orders, pieces, words and windows
# ---------------------------------------------------------------------------

def order_from_string(s, n):
    seen, out = set(), []
    for i in range(len(s) - n + 1):
        t = s[i:i + n]
        if t not in seen and len(set(t)) == n:
            seen.add(t)
            out.append(t)
    return out


def string_from_order(order):
    s = order[0]
    for a, b in zip(order, order[1:]):
        s += b[len(b) - shift(a, b):]
    return s


def is_superpermutation(s, n):
    return len({s[i:i + n] for i in range(len(s) - n + 1) if len(set(s[i:i + n])) == n}) == factorial(n)


def order_from_map(nxt, final, n=7):
    """The order whose marks are the keys of nxt (mark -> next mark of its piece) and whose
    last permutation is final. None if R o S is not one cycle through all permutations."""
    order, p = [], final
    for _ in range(factorial(n)):
        p = rot(nxt.get(p, p))
        order.append(p)
    if order[-1] != final or len(set(order)) != len(order):
        return None
    return order


class Order:
    """Pieces, piece words and windows of an order of all n! permutations.

    pieces[0] is the main path. Each piece is a dict: closed, marks, word, sel. sel[i] is the
    end position in the word of the window of marks[i]. edges lists every valid window as
    (piece, end position, permutation, class, selected)."""

    def __init__(self, order):
        n = self.n = len(order[0])
        self.letters = sorted(order[0])
        assert len(order) == factorial(n) == len(set(order))
        self.order = order
        succ = dict(zip(order, order[1:]))
        self.final = final = order[-1]
        succ[final] = order[0]
        self.length = n + sum(shift(a, b) for a, b in zip(order, order[1:]))
        marks = [p for p in order[:-1] if succ[p] != rot(p)] + [final]
        self.nxt = nxt = {p: unrot(succ[p]) for p in marks}
        assert set(nxt.values()) == set(marks)
        seen, self.pieces = set(), []
        for p in marks:
            if p in seen:
                continue
            cyc, q = [p], nxt[p]
            while q != p:
                cyc.append(q)
                q = nxt[q]
            seen.update(cyc)
            if final in cyc:
                i = cyc.index(final)
                path = cyc[i + 1:] + cyc[:i + 1]                 # first mark ... final mark
                word, sel = path[0][1:], [n - 1]
                for a, b in zip(path, path[1:]):
                    word += b[1:][n - 1 - dist(a, b):]
                    sel.append(len(word))
                self.pieces.insert(0, dict(closed=False, marks=path, word=word, sel=sel))
            else:
                ring = cyc[1:] + cyc[:1]
                word, sel = "", []
                for a, b in zip(cyc, ring):
                    word += b[1:][n - 1 - dist(a, b):]
                    sel.append(len(word))
                assert len(word) >= n - 1
                self.pieces.append(dict(closed=True, marks=ring, word=word, sel=sel))
        assert not self.pieces[0]["closed"]
        charge = sum(len(pc["word"]) for pc in self.pieces) - (n - 1)
        assert self.length == factorial(n) + n - 1 + charge                # L = 5046 + charge
        self.edges = []
        for i, pc in enumerate(self.pieces):
            chosen = dict(zip(pc["sel"], pc["marks"]))
            ends = range(1, len(pc["word"]) + 1) if pc["closed"] else range(n - 1, len(pc["word"]) + 1)
            for j in ends:
                t = self.window(i, j)
                if len(set(t)) == n - 1:
                    p = from_tail(t, self.letters)
                    self.edges.append((i, j, p, canon(p), j in chosen))
                assert j not in chosen or chosen[j][1:] == t               # marks are windows

    def window(self, i, j):
        pc, m = self.pieces[i], self.n - 1
        word = pc["word"]
        if not pc["closed"]:
            return word[j - m:j]
        return "".join(word[(j - m + t) % len(word)] for t in range(m))

    def marks(self):
        return sum(1 for e in self.edges if e[4])

    def is_tree(self):
        """Do the marks form a spanning tree of pieces and classes?"""
        parent = {}

        def find(a):
            while parent.setdefault(a, a) != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a
        classes = set()
        for i, _, _, c, chosen in self.edges:
            if chosen:
                a, b = find(("piece", i)), find(("class", c))
                if a == b:
                    return False
                parent[a] = b
                classes.add(c)
        return len(classes) == factorial(self.n - 1) and self.marks() == len(classes) + len(self.pieces) - 1

    def shared_windows(self):
        """Permutations that are a valid window of two different pieces."""
        where = defaultdict(set)
        for i, _, p, _, _ in self.edges:
            where[p].add(i)
        return [p for p, s in where.items() if len(s) > 1]

    def spare(self):
        return [k for k, e in enumerate(self.edges) if not e[4]]

    def tree_path(self, cls, piece):
        """Marks (edge numbers) on the path of the tree from a class to a piece."""
        adj = defaultdict(list)
        for k, (i, _, _, c, chosen) in enumerate(self.edges):
            if chosen:
                adj["piece", i].append((("class", c), k))
                adj["class", c].append((("piece", i), k))
        src, dst = ("class", cls), ("piece", piece)
        prev, queue = {src: None}, deque([src])
        while queue:
            v = queue.popleft()
            if v == dst:
                break
            for u, k in adj[v]:
                if u not in prev:
                    prev[u] = (v, k)
                    queue.append(u)
        out, v = [], dst
        while prev[v] is not None:
            v, k = prev[v]
            out.append(k)
        return out[::-1]

    def reselect(self, add, drop):
        """The order whose marks are the present ones with window `add` selected and mark `drop`
        unselected. None if that is not one cycle."""
        per = defaultdict(list)
        for k, (i, j, p, _, chosen) in enumerate(self.edges):
            if (chosen and k != drop) or k == add:
                per[i].append((j, p))
        nxt, final = {}, None
        for i, lst in per.items():
            ps = [p for _, p in sorted(lst)]
            if i == 0:
                final = ps[-1]
            if len(ps) >= 2:
                for a, b in zip(ps, ps[1:] + ps[:1]):
                    if a in nxt:
                        return None
                    nxt[a] = b
        return None if final is None else order_from_map(nxt, final, self.n)

    def gaps(self, i, add=None, drop=None):
        """Distances along the word between consecutive selected windows of piece i."""
        pc = self.pieces[i]
        pos = sorted(e[1] for k, e in enumerate(self.edges)
                     if e[0] == i and ((e[4] and k != drop) or k == add))
        out = [b - a for a, b in zip(pos, pos[1:])]
        if pc["closed"] and pos:
            out.append(pos[0] + len(pc["word"]) - pos[-1])
        return out

    def words(self):
        """The piece words, closed ones as their least rotation, so that two orders can be compared."""
        out = []
        for pc in self.pieces:
            w = pc["word"]
            out.append(min(w[k:] + w[:k] for k in range(len(w))) if pc["closed"] else "main " + w)
        return sorted(out)

    def arc_around(self, k):
        """The marks before and after the spare window number k on its piece."""
        i, j = self.edges[k][:2]
        pc = self.pieces[i]
        before = [t for t, e in enumerate(pc["sel"]) if e < j]
        t = before[-1] if before else len(pc["sel"]) - 1
        return pc["marks"][t], pc["marks"][(t + 1) % len(pc["sel"])]


# ---------------------------------------------------------------------------
# The three moves of the note
# ---------------------------------------------------------------------------

def exchange(model, add, rng, drop=None):
    """Lemma A: select a spare window and unselect a mark on the cycle it closes (a random one
    unless `drop` is given). Returns (kind, new Order)."""
    i, _, _, c, _ = model.edges[add]

    def kind_of(drop):
        zi, zj = model.edges[drop][:2]
        zpiece = model.pieces[zi]
        kept = len(zpiece["sel"]) - 1 + (1 if zi == i else 0)
        if not zpiece["closed"] and zj in (zpiece["sel"][0], zpiece["sel"][-1]):
            return "end of the main path"
        if zpiece["closed"] and kept < 2:
            return "piece with two marks"
        return "long gap" if max(model.gaps(zi, add, drop)) > model.n - 2 else "plain"
    if drop is None:
        path = model.tree_path(c, i)
        rare = [z for z in path if kind_of(z) != "plain"]
        drop = rng.choice(rare) if rare and rng.random() < 0.3 else rng.choice(path)
    kind = kind_of(drop)
    order = model.reselect(add, drop)
    assert order is not None, "an exchange did not give one cycle"
    new = Order(order)
    assert new.is_tree() and new.length <= model.length
    if kind == "plain":
        assert new.length == model.length and new.marks() == model.marks()
        assert new.words() == model.words()
    elif kind == "end of the main path":
        assert new.length < model.length
    elif kind == "piece with two marks":
        assert new.length < model.length and new.marks() == model.marks() - 1
    else:
        assert new.marks() == model.marks()
    return kind, new


def splice(model, add, mark, rng):
    """Lemma B: the spare window `add` of one piece is the mark `mark` of another. Merge the
    two pieces there, then drop one mark on the cycle this makes in the graph."""
    i, _, p, c, _ = model.edges[add]
    a, b = model.arc_around(add)
    nxt, final = dict(model.nxt), model.final
    assert nxt[a] == b and model.edges[mark][2] == p and model.edges[mark][0] != i
    nxt[a], nxt[p] = nxt[p], b                 # a -> old successor of p, p -> b
    if p == final:
        final = a                              # the dummy is now the arc that leaves a
    # the cycle of the graph is the mark p together with the path from its class to piece i
    route = [k for k in model.tree_path(c, i) if k != mark]
    z = model.edges[rng.choice([route[0], route[-1]])][2]
    before_z = next(x for x in nxt if nxt[x] == z)
    if z == final:
        final = before_z
    nxt[before_z] = nxt.pop(z)
    if nxt[before_z] == before_z:
        del nxt[before_z]
    order = order_from_map(nxt, final, model.n)
    assert order is not None, "a splice did not give one cycle"
    new = Order(order)
    assert new.is_tree() and new.length <= model.length and new.marks() <= model.marks() - 1
    return new


def twin_merge(pieces, pair):
    """Lemma 5: piece A has a row step with one end marked and the other a spare window, and a
    second piece runs along the twin step. Merge them and lose a mark. The second piece may be
    the main path: if one of its two removed arcs is the dummy, the order is cut at the new arc
    that the proof names."""
    ia, _, z1, q1, z2, e2 = pair
    nxt = {}
    for pc in pieces:
        nxt.update(zip(pc, pc[1:] + pc[:1]))
    final = pieces[0][-1]
    if z1 in pieces[ia]:                  # z1 marked, q1 = row_step(z1) spare; twin step e2 -> z2
        b = nxt[z1]
        nxt[z1], nxt[e2] = nxt.pop(z2), b
        if final in (e2, z2):             # e2 -> z2 or z2 -> g was the dummy: z1 -> g is the new one
            final = z1
    else:                                 # q1 marked, z1 spare
        a = next(x for x in nxt if nxt[x] == q1)
        before = next(x for x in nxt if nxt[x] == e2)
        nxt[before], nxt[a] = q1, nxt.pop(e2)
        # If before -> e2 was the dummy, before -> q1 is the new one and the last mark stays.
        if final == e2:                   # e2 -> z2 was the dummy: a -> z2 is the new one
            final = a
    return order_from_map(nxt, final)


# ---------------------------------------------------------------------------
# 4. Random tree-shaped orders
# ---------------------------------------------------------------------------

CIRCLES = []


def all_circles():
    if not CIRCLES:
        seen = set()
        for p in ALL:
            if p not in seen:
                c = circle(p)
                seen.update(c)
                CIRCLES.append(c)
    return CIRCLES


def random_tree(rng, main_len=40, damaged=3, twins=0, on_main=None):
    """Random pieces whose graph is a spanning tree: a main path with joins of shift 3, 4, 5,
    complete pieces with up to three marks removed, `twins` planted twin pairs, then insertion
    circles with six to two marks. Returns (pieces as lists of marks, planted pairs) or None.

    on_main = (place, first) plants one more twin pair whose second piece is the main path. The
    twin step is the last arc of the path ("last"), its first arc ("first") or the dummy itself
    ("dummy"). `first` says which end of the row step in the other piece is the mark."""
    parent, used, pieces, planted = {}, set(), [], []

    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def add(piece):
        roots = [find(canon(m)) for m in piece]
        if len(set(roots)) < len(roots) or any(m in used for m in piece):
            return False
        for r in roots[1:]:
            parent[find(r)] = find(roots[0])
        pieces.append(piece)
        used.update(piece)
        return True

    place = on_main[0] if on_main else None
    while True:
        path, classes = [rng.choice(ALL)], set()
        if place == "first":
            path.append(row_step(path[0]))
        classes.update(canon(m) for m in path)
        body = main_len - (place in ("last", "dummy"))
        for _ in range(3000):
            if len(path) == body:
                break
            d = rng.choices([1, 2, 3, 4], weights=[60, 25, 12, 3])[0]
            b = row_step(path[-1]) if d == 1 else rng.choice(successors(path[-1], d))
            if canon(b) not in classes:
                path.append(b)
                classes.add(canon(b))
        if len(path) < body:
            continue
        if place == "last":
            path.append(row_step(path[-1]))
        elif place == "dummy":
            path.append(circle(path[0])[5])               # its row step is the first mark
        if len({canon(m) for m in path}) == main_len:
            break
    add(path)
    if on_main:
        e, e1 = {"last": (path[-2], path[-1]), "first": (path[0], path[1]),
                 "dummy": (path[-1], path[0])}[place]
        z1, q1 = unrot(e1), rot(e)                        # the twin of the step e -> e1
        assert row_step(e) == e1 and row_step(z1) == q1
        short = [p for p in circle(z1) if p != (q1 if on_main[1] else z1)]
        if not add(short):
            return None
        planted.append((len(pieces) - 1, 0, z1, q1, e1, e))
    wanted = twins + len(planted)
    for _ in range(400):
        if len(planted) == wanted:
            break
        z1 = rng.choice(ALL)
        q1, z2, e2 = row_step(z1), rot(z1), unrot(row_step(z1))
        skipped = rng.choice([q1, z1])
        short = [p for p in circle(z1) if p != skipped]
        loop = circle(z2)
        if any(m in used for m in short + loop):
            continue
        both = canon(z1) if z1 in short else canon(q1)        # the class where the two pieces meet
        roots = [find(canon(m)) for m in short] + [find(canon(m)) for m in loop if canon(m) != both]
        if len(set(roots)) == len(roots) and add(short):
            assert add(loop)
            planted.append((len(pieces) - 2, len(pieces) - 1, z1, q1, z2, e2))
    made = 0
    for _ in range(4000):
        if made == damaged:
            break
        whole = complete_piece(rng.choice(ALL))
        gone = set(rng.sample(range(30), rng.choice([0, 1, 1, 2, 3])))
        keep, roots = [], set()
        for k, m in enumerate(whole):
            r = find(canon(m))
            if k not in gone and r not in roots and m not in used:
                roots.add(r)
                keep.append(m)
        if len(keep) >= 26 and add(keep):
            made += 1
    order = list(all_circles())
    rng.shuffle(order)
    for want in (6, 5, 4, 3, 2):
        for c in order:
            s = rng.randrange(6)
            chosen, roots = [], set()
            for m in c[s:] + c[:s]:
                r = find(canon(m))
                if m not in used and r not in roots and len(chosen) < want:
                    chosen.append(m)
                    roots.add(r)
            if len(chosen) == want:
                add(chosen)
    if len({find(canon(q)) for q in ALL}) != 1 or len(planted) < wanted:
        return None
    return pieces, planted


def order_of(pieces):
    nxt = {}
    for pc in pieces:
        nxt.update(zip(pc, pc[1:] + pc[:1]))
    return order_from_map(nxt, pieces[0][-1])


def check_random(seed, trees, moves, twin_trees, main_twin_trees=1):
    rng = random.Random(seed)
    stat, built = Counter(), 0
    while built < trees:
        made = random_tree(rng)
        if made is None:
            continue
        pieces, _ = made
        order = order_of(pieces)
        assert order is not None, "a spanning tree of pieces did not give one cycle"   # Lemma 4
        model = Order(order)
        assert model.is_tree() and len(model.pieces) == len(pieces)
        assert model.marks() == 719 + len(pieces)
        built += 1
        # pieces with two marks are rare on the cycles, so look for them on purpose
        small = {i for i, pc in enumerate(model.pieces) if pc["closed"] and len(pc["sel"]) == 2}
        found = 0
        for add in model.spare():
            i, _, p, c, _ = model.edges[add]
            if found == 3 or any(e[4] and e[2] == p for e in model.edges):
                continue
            hits = [z for z in model.tree_path(c, i) if model.edges[z][0] in small and model.edges[z][0] != i]
            if hits:
                kind, new = exchange(model, add, rng, drop=hits[0])
                assert kind == "piece with two marks"
                stat[f"exchange, {kind}, length shorter"] += 1
                found += 1
        for _ in range(moves):
            spare = model.spare()
            if not spare:
                break
            add = rng.choice(spare)
            i, _, p, _, _ = model.edges[add]
            owner = [k for k, e in enumerate(model.edges) if e[4] and e[2] == p]
            if owner and model.edges[owner[0]][0] != i:
                new = splice(model, add, owner[0], rng)
                stat["splice, length " + ("same" if new.length == model.length else "shorter")] += 1
            else:
                kind, new = exchange(model, add, rng)
                stat[f"exchange, {kind}, length " + ("same" if new.length == model.length else "shorter")] += 1
            model = new
    done = 0
    while done < twin_trees:
        made = random_tree(rng, main_len=30, damaged=0, twins=3)
        if made is None:
            continue
        pieces, planted = made
        base = Order(order_of(pieces))
        done += 1
        for pair in planted:
            order = twin_merge(pieces, pair)
            assert order is not None, "a twin merge did not give one cycle"
            new = Order(order)
            assert new.is_tree() and new.marks() == base.marks() - 1 and new.length <= base.length
            stat["twin merge, length " + ("same" if new.length == base.length else "shorter")] += 1
    # The same with the twin step on the main path: at its end, at its start, and as the dummy.
    # In four of the six cases one of the removed arcs is the dummy, and the length must drop.
    drops = {("last", True), ("dummy", True), ("first", False), ("dummy", False)}
    for on_main in [(place, first) for place in ("last", "first", "dummy") for first in (True, False)]:
        done = 0
        while done < main_twin_trees:
            made = random_tree(rng, main_len=30, damaged=0, on_main=on_main)
            if made is None:
                continue
            pieces, planted = made
            base = Order(order_of(pieces))
            assert base.is_tree()
            order = twin_merge(pieces, planted[0])
            assert order is not None, "a twin merge on the main path did not give one cycle"
            new = Order(order)
            assert new.is_tree() and new.marks() == base.marks() - 1 and new.length <= base.length
            assert new.length < base.length or on_main not in drops
            done += 1
            stat["twin merge on the main path, length "
                 + ("same" if new.length == base.length else "shorter")] += 1
    assert stat["exchange, plain, length shorter"] == 0
    print(f"4. Random orders: {built} trees, each move checked")
    for k, v in sorted(stat.items()):
        print(f"      {v:6,d}  {k}")
    return stat


# ---------------------------------------------------------------------------
# 5. Known strings
# ---------------------------------------------------------------------------

def known_strings(full):
    files = sorted((DATA / "known" / "5905").glob("*.txt"))
    files += [DATA / "corpus" / "strings_5905.txt", DATA / "corpus" / "strings_5906.txt",
              DATA / "known" / "egan_7_5906_all83.txt"]
    if full:
        files += [DATA / "corpus" / "strings_5907.txt", DATA / "corpus" / "strings_5908.txt"]
        files += [DATA / "known" / name for name in ("5907-jupiter.txt", "5908-egan.txt",
                                                      "5912-derived-from-872.txt", "5913-palindromic.txt")]
    seen = set()
    for f in files:
        if f.exists():
            for line in f.read_text().split():
                if len(line) > 5000 and set(line) <= set(START) and line not in seen:
                    seen.add(line)
                    yield line


def check_known(full):
    """Every known string as an order. Being a tree and sharing no window between pieces are
    properties of a shortest order with the most unit shifts, so for these strings they are
    observations, not theorems. What must hold for any tree-shaped order is that an exchange
    gives a string that is no longer."""
    stat, inside = Counter(), Counter()
    for s in known_strings(full):
        model = Order(order_from_string(s, 7))
        assert model.length <= len(s)
        stat["strings"] += 1
        stat["with unused letters"] += model.length < len(s)
        stat["with a window shared between pieces"] += bool(model.shared_windows())
        if not model.is_tree():
            stat["not a tree"] += 1
            continue
        stat["with a spare window"] += bool(model.spare())
        marks = {e[2]: e[0] for e in model.edges if e[4]}
        for add in model.spare():
            i, _, p, c, _ = model.edges[add]
            if marks.get(p, i) != i:
                continue                      # a mark of another piece: a splice, not an exchange
            inside[code_of(*model.arc_around(add))] += 1
            for drop in model.tree_path(c, i):
                order = model.reselect(add, drop)
                assert order is not None
                t = string_from_order(order)
                assert is_superpermutation(t, 7) and len(t) <= model.length
                stat["exchanges"] += 1
                stat["exchanges giving the same string"] += t == s
                stat["exchanges giving a shorter string"] += len(t) < model.length
    if not stat["strings"]:
        print("5. Known strings: no data files found, skipped")
        return stat

    def none_or(n, text):
        return f"{n} {text}" if n else f"no {text}"
    joins = ", ".join(f"{v} inside a {k}" for k, v in sorted(inside.items())) or "none"
    print(f"5. Known strings: {stat['strings']:,} strings; {stat['strings'] - stat['not a tree']:,} "
          f"are trees; {none_or(stat['with a window shared between pieces'], 'string')} has a window "
          f"shared between two pieces; {stat['with a spare window']} have spare windows ({joins}); "
          f"{stat['exchanges']} exchanges: {stat['exchanges giving the same string']} give the same "
          f"string, {stat['exchanges giving a shorter string']} a shorter one")
    return stat


# ---------------------------------------------------------------------------
# 6. What the rule says about the report's tables
# ---------------------------------------------------------------------------

# The 18 closed readings with 16 rows, 9 holes and one four, first mark after the four = START.
# Row word, closing four, and the place of the single 312 if there is one (all other joins 321).
# They come from an exhaustive enumeration outside this script; here they are only verified.
SIXTEEN_ROW_READINGS = [
    ("3666466646664666", "3241", None), ("4666466646664665", "2431", None),
    ("5466646664666466", "3241", None), ("5646664666466646", "3241", None),
    ("5664666466646664", "3241", None), ("6466466646663666", "4312", 0),
    ("6466466646663666", "4321", None), ("6466646664666465", "2431", None),
    ("6646664666346666", "2431", None), ("6646664666466645", "2431", None),
    ("6663466466646666", "4321", None), ("6663666466646646", "4312", 14),
    ("6663666466646646", "4321", None), ("6664366646664666", "2431", None),
    ("6664666466634666", "3241", None), ("6664666466646663", "2431", None),
    ("6666436664666466", "3241", None), ("6666466646643666", "4321", None),
]


def ring_marks(word, joins):
    """Marks of a closed piece given its row word and one join per row (the last one closes)."""
    p, marks = START, []
    for k, code in zip(word, joins):
        row = circle(p)[:int(k)]
        marks += row
        p = jump(row[-1], code)
    assert p == START, "the piece does not close"
    assert len({canon(m) for m in marks}) == len(marks)
    return marks


def ring_windows(marks):
    """Spare valid windows of a closed piece, as (index of the mark after which the window lies,
    permutation, how its class relates to the piece: 'outside', 'own mark' or 'own class')."""
    word, ends = "", []
    for a, b in zip(marks, marks[1:] + marks[:1]):
        word += b[1:][6 - dist(a, b):]
        ends.append(len(word))                    # the window of b ends here; b = marks[i + 1]
    classes = {canon(m) for m in marks}
    out = []
    for i, (lo, hi) in enumerate(zip([0] + ends, ends)):
        for j in range(lo + 1, hi):
            t = "".join(word[(j - 6 + k) % len(word)] for k in range(6))
            if len(set(t)) == 6:
                p = from_tail(t)
                kind = "own mark" if p in marks else "own class" if canon(p) in classes else "outside"
                out.append((i, p, kind))
    return word, out


def ring_label(marks):
    """(rows, holes, excess) of a closed piece in the report's sense."""
    joins = [d for d in (dist(a, b) for a, b in zip(marks, marks[1:] + marks[:1])) if d >= 2]
    return len(joins), 6 * len(joins) - len(marks), sum(d - 2 for d in joins)


def check_sixteen_rows():
    """The 18 readings of the companion with 16 rows, 9 holes and one four."""
    kinds = Counter()
    for word, close, odd in SIXTEEN_ROW_READINGS:
        joins = ["321"] * 15 + [close]
        if odd is not None:
            joins[odd] = "312"
        marks = ring_marks(word, joins)
        assert len(word) == 16 and len(marks) == 87                       # 9 holes
        assert Counter(dist(a, b) for a, b in zip(marks, marks[1:] + marks[:1])) == {1: 71, 2: 15, 3: 1}
        text, spare = ring_windows(marks)
        assert len(text) == 87 + 16 + 1
        assert bool(spare) == (close in THIRD_CLASS_FOURS)
        if not spare:
            kinds["four without a window"] += 1
            continue
        (i, p, kind), = spare
        if kind == "outside":
            # selecting the window gives an ordinary ring of 16 rows and 8 holes: score 8
            filled = marks[:i + 1] + [p] + marks[i + 1:]
            arcs = [code_of(a, b) for a, b in zip(filled, filled[1:] + filled[:1])]
            assert Counter(arcs) == {"21": 72, "321": 16} and len({canon(m) for m in filled}) == 88
            kinds["dense ring with one mark unselected"] += 1
        else:
            # the window is a permutation the piece already marks elsewhere: moving the mark there
            # gives a reading of the same word with the four in another place
            assert kind == "own mark"
            moved = [m for m in marks[:i + 1] if m != p] + [p] + [m for m in marks[i + 1:] if m != p]
            arcs = Counter(dist(a, b) for a, b in zip(moved, moved[1:] + moved[:1]))
            assert arcs == {1: 71, 2: 15, 3: 1} and len(moved) == 87
            kinds["same word read with the four elsewhere"] += 1
    assert kinds == {"dense ring with one mark unselected": 8, "same word read with the four elsewhere": 4,
                     "four without a window": 6}
    return kinds


def read(name):
    with (HERE / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def check_tables():
    options = read("mixed_options.csv")
    profiles = read("mixed_profiles.csv")

    def key(o):
        return tuple(int(o[k]) for k in ("stage", "r", "G", "companion_rows", "companion_excess",
                                         "pure_loops", "companion_score", "companion_holes"))
    opened = set(map(key, options))
    assert len(opened) == 755
    scores = [int(p["G"]) for p in profiles]
    assert min(scores) == 0 and max(scores) == 16          # used in section 8.3 of the note

    # (a) one-row companions: five marks of an insertion circle. With the extra tie-break
    #     "fewest non-pure closed pieces" they need at least two pure loops.
    one_row = sorted(o for o in opened if o[3] == 1)
    assert all(o[4:] == (0, o[5], -1, 1) for o in one_row) and len(one_row) == 13
    removed = [o for o in one_row if o[5] <= 1]
    assert sorted((o[0], o[1], o[2], o[5]) for o in removed) == [(7, 95, 4, 0), (8, 95, 4, 1), (8, 96, 3, 0)]
    per_profile = Counter(o[:3] for o in opened)
    gone = [o[:3] for o in removed if per_profile[o[:3]] == 1]
    assert sorted(gone) == [(7, 95, 4), (8, 96, 3)]
    print(f"6. Tables: one-row companions: {len(one_row)} options; with the extra tie-break the "
          f"{len(removed)} with at most one pure loop go, and with them {len(gone)} profiles "
          f"({len(per_profile) - len(gone)} profiles, {len(opened) - len(removed)} options left)")

    # (b) companions that are a complete piece with one mark missing
    short = sorted(o for o in opened if (o[3], o[7], o[4]) in ((6, 7, 0), (5, 1, 1)))
    assert [(o[1], o[3], o[5]) for o in short] == [(88, 6, 3), (89, 5, 2), (89, 6, 2), (90, 5, 1),
                                                   (90, 6, 1), (91, 5, 0), (91, 6, 0)]
    assert all(o[0] == 8 and o[1] + o[5] == 91 for o in short)
    whole = complete_piece(START)
    assert ring_label(whole) == (5, 0, 0) and not ring_windows(whole)[1]
    shapes = Counter()
    for k, gone in enumerate(whole):
        rest = whole[:k] + whole[k + 1:]
        (_, p, kind), = ring_windows(rest)[1]              # one spare window: the mark taken out
        assert p == gone and kind == "outside"
        shapes[ring_label(rest)] += 1
    assert shapes == {(6, 7, 0): 20, (5, 1, 1): 10}
    for row in ("146666", "236666", "326666", "416666"):   # the same in the report's row words
        marks = ring_marks(row, ["231"] + ["321"] * 5)
        assert ring_label(marks) == (6, 7, 0)
        assert [k for _, _, k in ring_windows(marks)[1]] == ["outside"]
    for row, close in (("56666", "3241"), ("66665", "2431")):
        marks = ring_marks(row, ["321"] * 4 + [close])
        assert ring_label(marks) == (5, 1, 1)
        assert [k for _, _, k in ring_windows(marks)[1]] == ["outside"]
    print(f"      complete piece minus one mark: {len(short)} options, all in Stage 8 with r + B = 91")

    # (c) the same string under two labels: a four on the main path against one more row
    def neighbour(o, part, up):
        stage, r, G, t, y, B, g, h = o
        s = 1 if up else -1
        if part == "main":
            return (stage - s, r - s, G + s, t, y, B, g, h)
        return (stage, r, G, t - s, y + s, B, g + s, h - 6 * s)
    stage7 = sorted(o for o in opened if o[0] == 7)
    assert len(stage7) == 9 and all(neighbour(o, "main", False) in opened for o in stage7)
    plain = [o for o in opened if o[0] == 8 and o[4] == 0]
    with_four = [o for o in opened if o[4] == 1]
    assert len(plain) == 653 and len(with_four) == 93
    main_up = [o for o in plain if neighbour(o, "main", True) in opened]
    comp_up = [o for o in plain if neighbour(o, "companion", True) in opened]
    comp_down = [o for o in with_four if neighbour(o, "companion", False) in opened]
    assert len(main_up) == 9 and {neighbour(o, "main", True) for o in main_up} == set(stage7)
    neither = [o for o in plain if o not in main_up and o not in comp_up]
    fixed_four = sorted({(o[3], o[7]) for o in with_four if o not in comp_down})
    assert fixed_four == [(4, 0), (13, 6)]                 # the report's two forced companion words
    print("      Stage 7: all 9 options have their Stage 8 partner (one more row, score one less, "
          "same companion) open")
    print(f"      Stage 8, ordinary companion: {len(main_up)} of {len(plain)} options have an open "
          f"partner with a four on the main path, {len(comp_up)} have one with a four on the "
          f"companion, {len(neither)} have neither")
    print(f"      companion with a four: {len(comp_down)} of {len(with_four)} options have the "
          f"ordinary partner (one more row, score one less) open")

    # (d) the 16-row companion with a four against the 16-row ring of score 8
    assert (8, 80, 13, 16, 1, 0, -10, 9) in opened
    kinds = check_sixteen_rows()
    print(f"      16 rows, 9 holes, one four: of {len(SIXTEEN_ROW_READINGS)} readings, "
          f"{kinds['dense ring with one mark unselected']} are the ring of 16 rows and 8 holes (score 8) "
          f"with one mark unselected, {kinds['same word read with the four elsewhere']} are two words "
          f"read twice, {kinds['four without a window']} have a four without a window")

    # (e) all-complete cases at 5,904
    rows = [r for r in read("all_complete.csv") if r["length"] == "5904" and r["status"] == "open"]
    shifts = {(int(r["X"]), int(r["B"])): r["open_exceptional_shifts"] for r in rows}
    still = set(shifts)
    # Group 37 closes exactly X=1, B=6..9. Check the case table against the receipts.
    one_four_top = 5 if any(g["completed_group"] == "5904-u8-X1-B6-9"
                            for g in read("group_results.csv")) else 9
    assert still == {(X, B) for X, top in enumerate((8, one_four_top, 3)) for B in range(top + 1)}
    assert all(int(r["r"]) == 92 - int(r["X"]) - int(r["B"]) for r in rows)
    assert {(X, v) for (X, _), v in shifts.items()} == {(0, "none"), (1, "4"), (2, "4+4"), (2, "5 or 4+4")}
    lines = []
    for X in (0, 1, 2):
        B_all = sorted(B for x, B in still if x == X)
        up = [B for B in B_all if (X + 1, B) in still]
        down = [B for B in B_all if X and (X - 1, B) in still]
        lines.append((X, B_all, up, down))
    partners = list(range(min(8, one_four_top) + 1))
    assert [(X, up, down) for X, _, up, down in lines] == [
        (0, partners, []), (1, [0, 1, 2, 3], partners), (2, [], [0, 1, 2, 3])]
    print(f"      all complete: one more four on the main path stays open for X=0 only when B <= {partners[-1]} and for "
          "X=1 only when B <= 3; never for X=2")

    # A spare window of the main path whose class is marked by a complete piece: selecting it and
    # unselecting that mark gives a mixed configuration whose companion is a complete piece with
    # one mark missing (inside a row, or at a row end). The main path then has `rows` rows and
    # `excess` left. Which of these mixed configurations are open options? In every option the
    # scores obey g = 2 + (all excess) + B - G, which gives the main score to look up.
    assert all(o[6] == 2 + (8 - o[0]) + o[4] + o[5] - o[2] for o in opened)

    def mates(rows, excess, B):
        return tuple(excess + y <= 1 and (8 - excess, rows, 2 + excess + y + B - g, t, y, B, g, h) in opened
                     for t, y, g, h in ((6, 0, -9, 7), (5, 1, -8, 1)))
    allowed = defaultdict(list)
    for (X, B), kinds in sorted(shifts.items()):
        r = 92 - X - B
        windows = {"231": (r - 1, X)}
        if "4" in kinds:                                   # '4' or '4+4'
            windows["four"] = (r, X - 1)
        if "5" in kinds.split(" or "):
            windows["end of the five"] = (r, X - 1)
            windows["middle of the five"] = (r + 1, X - 2)
        for kind, (rows2, excess) in windows.items():
            if any(mates(rows2, excess, B)):
                allowed[X, kind].append((B,) + mates(rows2, excess, B))
    full = [(0, True, True), (1, True, True), (2, True, True), (3, True, False)]
    assert allowed == {(0, "231"): full, (1, "four"): full, (2, "middle of the five"): full[:2]}
    print("      all complete: a spare window of the main path can lie in a class marked by a complete "
          "piece only inside a 231 for X=0 (B <= 3), inside the four for X=1 (B <= 3), or in the "
          "middle of a single five for X=2 (B <= 1)")
    # The other way round (section 8.6): the main path of one of the seven options gives up a mark
    # and all eight pieces are complete. A 231 or a four may appear for every B, a five only for
    # B <= 1.
    for o in short:
        assert (0, o[5]) in still and (1, o[5]) in still
        assert ("5" in shifts[2, o[5]].split(" or ")) == (o[5] <= 1)
    return dict(removed=removed, short=short, main_up=main_up, comp_up=comp_up, comp_down=comp_down,
                neither=neither, allowed=dict(allowed))


def main(quick=False):
    check_distance(20_000 if quick else 200_000)
    check_catalogue()
    check_slides()
    check_twins()
    if quick:
        check_random(seed=5, trees=2, moves=40, twin_trees=1, main_twin_trees=1)
    else:
        check_random(seed=5, trees=12, moves=150, twin_trees=6, main_twin_trees=3)
    check_known(full=not quick)
    check_tables()


if __name__ == "__main__":
    main(quick="--quick" in sys.argv[1:])
