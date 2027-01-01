"""Do the weights of finish_groups.cpp rule out what the program says?  A second program, from the definitions.

finish_groups writes every set of weights it used (env CERT=FILE, with SETS=1, one main path).  Here rows, blocks, supports, sets
of seven and all sums are worked out again from docs/n7_restrictions/short_companions.py, in whole numbers.  Checked: the groups
together hold every set of seven complete supports in a forest with the main; each set is ruled out by weights that hold for all rows
and loops still allowed, or handed on to a smaller group or to the companion search; a row or loop is only dropped if it wastes more than
any set left can.  The companion search itself is not repeated.

usage: check_groups.py MAIN CERT [--options FILE] [--only-b B]
  MAIN: a file with one line "r:m word". Options default to this folder's options.txt.
  For a custom options file or an ONLYB test, supply the same settings explicitly.
"""
import argparse
import sys
from itertools import permutations
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "docs" / "n7_restrictions"))
import short_companions as s  # noqa: E402

CODES = ["321", "312", "231", "213", "132"]
WORDS = list(permutations(range(1, 8)))                  # mark number: place in this order; the classes are the first 720
NUM = {w: i for i, w in enumerate(WORDS)}
CLS = np.array([NUM[s.cls(w)] for w in WORDS])
STEP = [NUM[s.rowstep(w)] for w in WORDS]
JOIN = np.array([[NUM[s.join(w, c)] for c in CODES] for w in WORDS])
ROWS = np.zeros((5040, 6), int)                          # the marks of the row that starts at p
for p in range(5040):
    ROWS[p, 0] = p
    for j in range(1, 6):
        ROWS[p, j] = STEP[ROWS[p, j - 1]]
CIRCLES = sorted({tuple(sorted(CLS[r])) for r in ROWS})
assert len(CIRCLES) == 840 and CLS.max() == 719


def blocks():
    """Ends and starts that joins connect; for an end the start of the same class in its block."""
    of_end, of_start, n = [-1] * 5040, [-1] * 5040, 0
    ends_to = [[] for _ in range(5040)]
    for q in range(5040):
        for p in JOIN[q]:
            ends_to[p].append(q)
    for q0 in range(5040):
        if of_end[q0] < 0:
            of_end[q0], todo = n, [q0]
            while todo:
                for p in JOIN[todo.pop()]:
                    if of_start[p] < 0:
                        of_start[p] = n
                        for q in ends_to[p]:
                            if of_end[q] < 0:
                                of_end[q] = n
                                todo.append(q)
            n += 1
    start = {(b, CLS[p]): p for p, b in enumerate(of_start)}
    assert n == 840 and len(start) == 5040
    pair = np.array([start[of_end[q], CLS[q]] for q in range(5040)])
    assert not (JOIN == pair[:, None]).any()             # no join leads back into the class just left
    return np.array(of_end), np.array(of_start), pair


OF_END, OF_START, PAIR = blocks()


def main_classes(word):
    p, i, out = 0, 0, []
    while i < len(word):
        n = int(word[i])
        out += list(CLS[ROWS[p, :n]])
        q, i = ROWS[p, n - 1], i + 1
        if i == len(word):
            break
        k = 0
        if word[i] == "[":
            k, i = CODES.index(word[i + 1:i + 4]), i + 5
        p = JOIN[q, k]
    assert len(set(out)) == len(out)
    return frozenset(map(int, out))


def attach(comps, piece):
    if any(len(c & piece) > 1 for c in comps):
        return None
    hit = [c for c in comps if c & piece]
    return [c for c in comps if not c & piece] + [piece.union(*hit)]


def sets_of_seven(fit, comps, at=0, got=()):
    if len(got) == 7:
        yield got
        return
    for a in range(at, len(fit) - 6 + len(got)):
        q = attach(comps, SUP[fit[a]])
        if q is not None:
            yield from sets_of_seven(fit, q, a + 1, got + (fit[a],))


class Node:
    """Some supports placed, the sets that hold them, and the rows and loops still allowed."""

    def __init__(self, k, b, sets, parent):
        self.k, self.b, self.sets = k, b, sets
        pre = {x[:k] for x in sets}
        assert len(pre) == 1
        comps = [MAIN]
        for a in pre.pop():
            comps = attach(comps, SUP[a])
        lab = np.full(720, -1)
        for i, c in enumerate(comps):
            lab[list(c)] = i
        g = lab[CLS[ROWS]]
        ok = np.ones((5040, 6), bool)
        for j in range(1, 6):
            for i in range(j):
                ok[:, j] &= ~((g[:, j] >= 0) & (g[:, j] == g[:, i]))
            ok[:, j] &= ok[:, j - 1]
        self.row = ok & parent.row if parent else ok
        fits = [all(len(c.intersection(x)) < 2 for c in comps) for x in CIRCLES]
        # Batch::solve rebuilds legal loops from the child's components, even
        # when a parent sweep dropped some of them.
        self.loop = np.array(fits)
        self.tables()

    def tables(self):
        self.miss = np.zeros((len(self.sets), 720), np.int64)
        idx, at, own, n = [], [], [], 0
        for i, x in enumerate(self.sets):
            comps = [MAIN]
            for a in x:
                comps = attach(comps, SUP[a])
            self.miss[i] = 1
            for c in comps:
                self.miss[i, list(c)] = 0
                idx += c
                at.append(n)
                own.append(i)
                n += len(c)
        self.idx, self.at, self.own = np.array(idx), np.array(at), np.array(own)

    def sweep(self, w, u, h, t):
        assert (h >= 0).all()
        total = np.bincount(OF_START, weights=h, minlength=840).astype(np.int64)
        ub = np.zeros(840, np.int64)
        ub[OF_END] = u
        assert (ub[OF_END] == u).all()                   # one value for a block
        ends = ROWS                                      # a row of l classes ends at its l-th mark
        value = np.cumsum(w[CLS[ROWS]], 1) + u[ends] - h[PAIR[ends]] + (total[OF_START] - ub[OF_START] - h)[:, None]
        q = max(1, value[self.row].max())
        c = w[np.array(CIRCLES)].sum(1)
        top = c[self.loop].max() if self.b else 0
        low = min(0, w.min())
        f = self.miss @ w + np.bincount(self.own, weights=np.minimum.reduceat(w[self.idx], self.at),
                                        minlength=len(self.sets)).astype(np.int64)
        room = t * q + self.b * top - self.b * low - f
        keep = room >= 0
        gone = int((~keep).sum())
        self.sets = [x for x, y in zip(self.sets, keep) if y]
        if self.sets:
            most = room.max()
            self.row &= q - value <= most
            if self.b:
                self.loop &= top - c <= most
            if gone:
                self.tables()
        return gone


def expected_loop_counts(pair, options, only_b=None):
    masks = {}
    for line in Path(options).read_text().splitlines():
        if not line.strip():
            continue
        key, mask, *_ = line.split()
        mask = int(mask)
        if key in masks or not 0 < mask < 512:
            raise ValueError(f"invalid or duplicate option: {line}")
        masks[key] = mask
    if pair not in masks:
        raise ValueError(f"no ordinary companion options for {pair}")
    expected = {b for b in range(9) if masks[pair] & (1 << b)}
    if only_b is not None:
        if only_b not in expected:
            raise ValueError(f"loop count {only_b} not allowed for {pair}")
        expected = {only_b}
    return expected


def check(main, cert, options=Path(__file__).with_name("options.txt"), only_b=None):
    global MAIN, SUP
    pair, word = Path(main).read_text().split()
    expected = expected_loop_counts(pair, options, only_b)
    r, MAIN, SUP = int(pair.split(":")[0]), main_classes(word), []
    assert len(MAIN) == int(pair.split(":")[1])
    nodes, all_sets, seen, total = [], None, {}, {"out": 0, "searched": 0, "weights": 0, "groups": 0}
    waiting, ended = [], False                           # sets handed on, with their node
    node = None
    for line in open(cert):
        kind, *v = line.split()
        if kind == "SUPPORT":
            SUP.append(frozenset(map(int, v)))
            continue
        if all_sets is None:
            assert {frozenset(WORDS[c] for c in x) for x in SUP} == set(map(frozenset, s.supports())) and len(SUP) == 504
            fit = [a for a in range(504) if len(SUP[a] & MAIN) < 2]
            all_sets = {frozenset(x) for x in sets_of_seven(fit, [MAIN])}
        if kind == "SWEEP":
            v = np.array(v, np.int64)
            total["out"] += node.sweep(v[:720], v[720:5760], v[5760:], 97 - r - node.b)
            total["weights"] += 1
            continue
        if kind == "SEARCHED":
            assert len(node.sets) == int(v[0])
            total["searched"] += len(node.sets)
            node.sets = []
            continue
        if node and node.sets:                           # what is left goes on in later groups
            waiting.append((node, {frozenset(x) for x in node.sets}))
        if kind == "END":
            ended = True
            break
        k, b, x = int(v[1]), int(v[2]), list(map(int, v[3:]))
        sets = [tuple(x[i:i + 7]) for i in range(0, len(x), 7)]
        mine, parent = {frozenset(y) for y in sets}, None
        assert len(mine) == len(sets)
        for i, (up, left) in enumerate(waiting):
            if up.b == b and mine <= left:
                parent = up
                left -= mine
                break
        if parent is None:                               # a new group
            assert mine <= all_sets and not mine & seen.setdefault(b, set())
            seen[b] |= mine
        waiting = [z for z in waiting if z[1]]
        node = Node(k, b, sets, parent)
        total["groups"] += 1
    assert ended and not waiting and seen and all(x == all_sets for x in seen.values())
    if set(seen) != expected:
        raise ValueError(f"{pair}: expected loop counts {sorted(expected)}, saw {sorted(seen)}")
    assert total["out"] + total["searched"] == len(all_sets) * len(seen)
    print(f"{pair}: {len(all_sets)} sets for {len(seen)} numbers of loops, all accounted for: {total['out']} ruled out by "
          f"{total['weights']} sets of weights in {total['groups']} groups, {total['searched']} left for the companion search")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("main")
    parser.add_argument("cert")
    parser.add_argument("--options", type=Path, default=Path(__file__).with_name("options.txt"))
    parser.add_argument("--only-b", type=int)
    args = parser.parse_args()
    check(args.main, args.cert, args.options, args.only_b)
