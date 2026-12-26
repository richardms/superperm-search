"""Shared pieces: the board (1-cycles and 2-cycles of n), a kernel as arrays, and the exact solver with a chosen
order of loops. The solver is superperm.forest's search unchanged; only the order in which loops are tried differs."""
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from superperm import routes as R  # noqa: E402
from superperm.forest import _search  # noqa: E402
from superperm.kernel import tables  # noqa: E402
from superperm.routes import build_string, lay  # noqa: E402

DATA = ROOT / "data/route_training_set"


class Board:
    def __init__(self, n):
        t = tables(n)
        self.n, self.nr, self.nq = n, t.n_cycles, t.n_two_cycles
        self.members = np.array(t.tc_cycles)                      # (2-cycles, n-1) 1-cycles of each


@lru_cache(maxsize=None)
def board(n):
    return Board(n)


class Kernel:
    """on: 1-cycles of the route. bad: 2-cycles no loop may use (the route uses them in part, or holds two of their
    1-cycles)."""
    def __init__(self, text, n, start=0):
        b, k = board(n), lay(text, n, start)
        if k is None:
            raise ValueError(f"{text} is no route at n={n}: it visits a 1-cycle twice")
        self.text, self.n, self.start, self.laid = text, n, start, k
        self.on = np.zeros(b.nr, bool)
        self.on[k.cycles] = True
        self.hits = self.on[b.members].sum(1)
        self.bad = self.hits > 1
        self.bad[sorted(k.forbidden)] = True
        self.need = (b.nr - len(k.cycles)) // (n - 2) if (b.nr - len(k.cycles)) % (n - 2) == 0 else -1


def solve(k: Kernel, order=None, cap=300_000, seed=0, restarts=(3_000, 100_000), check=True):
    """Exact search for loops that finish the kernel. order: a score per 2-cycle, or per (2-cycle, place of the
    1-cycle it hangs from) as an array (2-cycles, n-1); higher is tried first. None ranks all options once at random,
    the same for every 1-cycle. "settle" shuffles the options of each 1-cycle on its own, step for step as
    superperm.forest.settle does. -> (status, loops, nodes)"""
    b, n = board(k.n), k.n
    nr, nb, on = b.nr, n - 2, k.on
    if k.need < 0:
        return "dead", None, 0
    if k.need == 0:
        return ("works", [], 0) if build_string(k.text, [], n, k.start) else ("dead", None, 0)
    use, hang, brings, place = [], [], [], []
    for q in np.flatnonzero(~k.bad):
        members = b.members[q].tolist()
        for a in [c for c in members if on[c]] or members:
            use.append(int(q))
            hang.append(a)
            place.append(members.index(a))
            brings.append([c for c in members if c != a])
    if not use:
        return "dead", None, 0
    use = np.array(use)
    rng = np.random.default_rng(seed)
    own = isinstance(order, str)
    if own:
        assert order == "settle", order
        key = np.zeros(len(use))
    elif order is None:
        key = rng.random(len(use))
    else:
        order = np.asarray(order, float)
        key = -(order[use] if order.ndim == 1 else order[use, place]) + 1e-9 * rng.random(len(use))
    lists = [[] for _ in range(nr)]
    for o in np.argsort(key, kind="stable"):
        for c in brings[o]:
            lists[c].append(o)
    rn = np.array([len(x) for x in lists], np.int32)
    ro = np.full((nr, max(1, rn.max())), -1, np.int32)
    for c in range(nr):
        ro[c, :rn[c]] = rng.permutation(np.array(lists[c], np.int32)) if own else lists[c]
    hang, brings = np.array(hang, np.int32), np.array(brings, np.int32)
    sol, total = np.zeros(nr, np.int32), 0
    for limit in [c for c in restarts if c < cap] + [cap]:
        d, nodes = _search(hang, brings, ro, rn, on, rng.permutation(nr).astype(np.int32), limit, sol, nb)
        total += int(nodes)
        if d != -2:
            break
    if d == -2:
        return "open", None, total
    if d == -1:
        return "dead", None, total
    loops = sorted(int(use[o]) for o in sol[:d])
    if check:
        assert build_string(k.text, loops, n, k.start), k.text
    return "works", loops, total


def hangs(k: Kernel, loops):
    """For a set of loops that finishes the kernel: the place (0..n-2) of the 1-cycle each loop hangs from."""
    b, reached, left, out = board(k.n), k.on.copy(), list(loops), {}
    while left:
        rest = []
        for q in left:
            hit = np.flatnonzero(reached[b.members[q]])
            if len(hit) == 1:
                out[q] = int(hit[0])
            else:
                rest.append(q)
        assert len(rest) < len(left), "not a tree"
        for q in left:
            if q in out:
                reached[b.members[q]] = True
        left = rest
    return out


def closes_cycle(parent, hang, rest):
    """Would attaching the new 1-cycles to hang close a directed cycle?"""
    while parent[hang] != -1:
        hang = parent[hang]
    return hang in rest
