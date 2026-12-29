"""A second program for finish.cpp, for a sample of main paths.

Plain Python from the definitions in docs/n7_restrictions/short_companions.py, with weights from an LP solver (HiGHS).
It takes every set of seven complete supports in a forest with the main path, without any weights test before the set is
complete, and looks for B pure loops and one closed ordinary companion of 97-r-B rows through all that is left.
It uses neither the chain row nor any code of finish.cpp.

usage: check_finish.py MAINS [options.txt]     MAINS: lines "r:m word"
"""
import sys
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import csr_matrix
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "docs" / "n7_restrictions"))
import short_companions as s
CODES = ["321", "312", "231", "213", "132"]
SUPPORTS = [frozenset(x) for x in s.supports()]
CIRCLES = []                                             # (classes, the six marks)
seen = set()
for c in {c for x in SUPPORTS for c in x}:
    for k in range(7):
        p = c[k:] + c[:k]
        if p in seen:
            continue
        marks = [p]
        for _ in range(5):
            marks.append(s.rowstep(marks[-1]))
        seen.update(marks)
        CIRCLES.append((frozenset(map(s.cls, marks)), marks))
assert len(CIRCLES) == 840 and len(seen) == 5040
CLASSES = sorted(set().union(*SUPPORTS))
OF = {c: [k for k, x in enumerate(CIRCLES) if c in x[0]] for c in CLASSES}


def attach(comps, piece):
    keep, new = [], set(piece)
    for c in comps:
        k = len(c & piece)
        if k > 1:
            return None
        if k:
            new |= c
        else:
            keep.append(c)
    return keep + [new]


def sets_of_seven(eligible, comps, k=7, at=0):
    if k == 0:
        yield comps
        return
    for a in range(at, len(eligible) - k + 1):
        q = attach(comps, eligible[a])
        if q is not None:
            yield from sets_of_seven(eligible, q, k - 1, a + 1)


def weights(missing):
    """Largest total weight on the missing classes with at most 1 on every circle."""
    ix = {c: i for i, c in enumerate(missing)}
    rows, cols = [], []
    for k, (cl, _) in enumerate(CIRCLES):
        for c in cl:
            if c in ix:
                rows.append(k)
                cols.append(ix[c])
    A = csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(840, len(ix)))
    z = linprog(-np.ones(len(ix)), A_ub=A, b_ub=np.ones(840), bounds=(0, None), method="highs")
    assert z.status == 0
    w = np.maximum(z.x, 0)
    w /= max(1.0, float((A @ w).max()))
    return dict(zip(missing, w)), float(w.sum())


class Finish:
    def __init__(self, comps, t, loops):
        self.comps, self.t, self.loops, self.nodes = comps, t, loops, 0
        self.where = {c: i for i, x in enumerate(comps) for c in x}
        self.missing = [c for c in CLASSES if c not in self.where]
        self.w, self.total = weights(self.missing)

    def waste(self, row):
        return max(0.0, 1 - sum(self.w.get(c, 0) for c in row))

    def complete(self, comps, loops):
        """Do `loops` pure loops finish the components?"""
        met = set().union(*comps)
        gap = next((c for c in self.missing if c not in met), None)
        if not loops:
            return gap is None and len(comps) == 1
        for k in (OF[gap] if gap else range(840)):
            q = attach(comps, CIRCLES[k][0])
            if q is not None and self.complete(q, loops - 1):
                return True
        return False

    def walk(self, q, i, used, hit, left):
        """Rows 1..i are placed, q is the last mark."""
        if i == self.t:
            if self.start not in [s.join(q, c) for c in CODES]:
                return False
            comps = attach(self.comps, frozenset(used))
            return comps is not None and self.complete(comps, self.loops)
        for code in CODES:
            p = s.join(q, code)
            row, u, h = [], set(used), set(hit)
            for _ in range(6):
                c = s.cls(p)
                if c in u or self.where.get(c) in h:
                    break
                u.add(c)
                row.append(c)
                if c in self.where:
                    h.add(self.where[c])
                z = self.waste(row)
                if z <= left:
                    self.nodes += 1
                    if self.walk(p, i + 1, u, h, left - z):
                        return True
                p = s.rowstep(p)
        return False

    def exists(self):
        slack = self.t + self.loops - self.total + 1e-6
        if slack < 0:
            return False
        self.room = True
        # the missing class with the fewest rows that waste little enough
        choice = {}
        for k, (_, marks) in enumerate(CIRCLES):
            if self.waste(CIRCLES[k][0]) > slack:
                continue
            for a in range(6):
                for n in range(1, 7):
                    ms = [marks[(a + j) % 6] for j in range(n)]
                    row = [s.cls(m) for m in ms]
                    comp = [self.where[c] for c in row if c in self.where]
                    if len(set(comp)) == len(comp) and self.waste(row) <= slack:
                        for c in row:
                            choice.setdefault(c, []).append((ms, row, comp))
        x = min(self.missing, key=lambda c: len(choice.get(c, ())))
        for ms, row, comp in choice.get(x, ()):
            self.start = ms[0]
            self.nodes += 1
            if self.walk(ms[-1], 1, set(row), set(comp), slack - self.waste(row)):
                return True
        if self.loops:
            for k in OF[x]:
                q = attach(self.comps, CIRCLES[k][0])
                if q is not None:
                    f = Finish(q, self.t, self.loops - 1)
                    if f.exists():
                        return True
                    self.nodes += f.nodes
        return False


def check(pair, word, loops):
    rows, _ = s.walk(word)
    main = frozenset(s.classes_of(rows))
    r, m = map(int, pair.split(":"))
    assert len(rows) == r and len(main) == m == sum(map(len, rows))
    eligible = [x for x in SUPPORTS if len(x & main) <= 1]
    n = room = nodes = found = 0
    for comps in sets_of_seven(eligible, [set(main)]):
        n += 1
        for b in loops:
            f = Finish(comps, 97 - r - b, b)
            f.room = False
            found += f.exists()
            room += f.room
            nodes += f.nodes
    return n, room, nodes, found


if __name__ == "__main__":
    table = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "options.txt"
    options = {a: [b for b in range(16) if int(x) >> b & 1] for a, x, _ in map(str.split, table.open())}
    for line in open(sys.argv[1]):
        pair, word = line.split()
        print(pair, "sets %d, with room %d, rows %d, finishes %d" % check(pair, word, options[pair]), flush=True)
