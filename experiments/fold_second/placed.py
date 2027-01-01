"""A main path with closed pieces already in place, the exact solver for the loops that are left, and the loop map of
experiments/fold_map for it, network and weights unchanged.

A piece mostly touches no 1-cycle of the main path: a loop has to link it. So the main path is one node, each piece
(or two that share a 1-cycle) that stands apart is one node, every other 1-cycle is a node, and the loops must join all nodes into a tree. The
search is superperm.forest's own, run on nodes."""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[2]
for d in ("", "experiments/fold_map"):
    sys.path.insert(0, str(ROOT / d))
from common import board, closes_cycle  # noqa: E402


def script(folder, name):
    """Other folders have a finish.py and a net.py too, so these two are loaded by path under names of their own."""
    full = f"{folder}_{name}"
    if full not in sys.modules:
        spec = importlib.util.spec_from_file_location(full, ROOT / f"experiments/{folder}/{name}.py")
        sys.modules[full] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules[full])
    return sys.modules[full]


finish, net = script("route_net_second", "finish"), script("fold_map", "net")
build, lay, parts = finish.build, finish.lay, finish.parts
encode, prepare = net.encode, net.prepare
from superperm.forest import _search  # noqa: E402
from superperm.kernel import tables  # noqa: E402


class Placed:
    """on: 1-cycles of the main path and of pieces that share one with it. apart: 1-cycles of the other pieces.
    node: the node of each 1-cycle. bad: 2-cycles no loop may use."""
    def __init__(self, text, pieces=(), n=7, start=0):
        b, t = prepare(board(n)), tables(n)
        self.text, self.n, self.main = text, n, lay(text, n, start)
        self.walks = [lay(kind, n, s) for kind, s in pieces]
        self.on, self.apart, self.node = np.zeros(b.nr, bool), np.zeros(b.nr, bool), np.arange(b.nr)
        groups = [set(self.main.cycles)]                       # main path and pieces, joined where they share a 1-cycle
        for w in self.walks:
            met = [g for g in groups if g & set(w.cycles)]
            assert all(len(g & set(w.cycles)) == 1 for g in met)
            groups = [g for g in groups if g not in met] + [set(w.cycles).union(*met)]
        for g in groups:
            (self.on if self.main.cycles[0] in g else self.apart)[list(g)] = True
            self.node[list(g)] = min(g)
        self.root = int(np.flatnonzero(self.on)[0])
        nodes = np.sort(self.node[b.members], 1)
        self.bad = (nodes[:, 1:] == nodes[:, :-1]).any(1)                       # two 1-cycles of one node
        self.bad[sorted(self.main.forbidden)] = True
        for w in self.walks:
            self.bad[np.unique(t.tc[np.array(parts.exits_of(w))])] = True
        self.hits = self.on[b.members].sum(1)
        left = len(set(self.node.tolist())) - 1
        self.need = left // (n - 2) if left % (n - 2) == 0 else -1

    def string(self, loops):
        return build(self.main, self.walks, loops) if self.n == 7 else None


def solve(k, order=None, cap=300_000, seed=0, restarts=(3_000, 100_000)):
    """common.solve on nodes; the same orders, draws and restarts, so without pieces it takes the same steps."""
    b, n = board(k.n), k.n
    assert k.need > 0
    use, hang, brings, place = [], [], [], []
    for q in np.flatnonzero(~k.bad):
        members = b.members[q].tolist()
        for a in [c for c in members if k.on[c]] or members:
            use.append(int(q))
            hang.append(int(k.node[a]))
            place.append(members.index(a))
            brings.append([int(k.node[c]) for c in members if c != a])
    use, rng = np.array(use), np.random.default_rng(seed)
    own = isinstance(order, str)
    if own:
        assert order == "settle", order
        key = np.zeros(len(use))
    elif order is None:
        key = rng.random(len(use))
    else:
        order = np.asarray(order, float)
        key = -(order[use] if order.ndim == 1 else order[use, place]) + 1e-9 * rng.random(len(use))
    lists = [[] for _ in range(b.nr)]
    for o in np.argsort(key, kind="stable"):
        for c in brings[o]:
            lists[c].append(o)
    rn = np.array([len(x) for x in lists], np.int32)
    ro = np.full((b.nr, max(1, rn.max())), -1, np.int32)
    for c in range(b.nr):
        ro[c, :rn[c]] = rng.permutation(np.array(lists[c], np.int32)) if own else lists[c]
    hang, brings = np.array(hang, np.int32), np.array(brings, np.int32)
    done = k.on | (k.node != np.arange(b.nr))                                   # only one 1-cycle stands for a node
    done[k.root] = True
    sol, total = np.zeros(b.nr, np.int32), 0
    for limit in [c for c in restarts if c < cap] + [cap]:
        d, nodes = _search(hang, brings, ro, rn, done, rng.permutation(b.nr).astype(np.int32), limit, sol, n - 2)
        total += int(nodes)
        if d != -2:
            break
    if d < 0:
        return ("open" if d == -2 else "dead"), None, total
    return "works", sorted(int(use[o]) for o in sol[:d]), total


def hangs(k, loops):
    """The place of the 1-cycle each loop of a finish hangs from, seen from the main path."""
    b, reached, left, out = board(k.n), {k.root}, list(loops), {}
    while left:
        rest = []
        for q in left:
            hit = [a for a, c in enumerate(b.members[q]) if int(k.node[c]) in reached]
            if len(hit) == 1:
                out[q] = hit[0]
            else:
                rest.append(q)
        assert len(rest) < len(left), "not a tree"
        for q in set(left) - set(rest):
            reached.update(k.node[b.members[q]].tolist())
        left = rest
    return out


def view(k, given, see="given"):
    """The network's input. see="given": a piece that stands apart looks like loops already given, the one thing of
    the kind the network knows from its training. see="main": it looks like a part of the main path."""
    b = board(k.n)
    on = k.on | k.apart if see == "main" else k.on
    ring, loop, glob, cand = encode(b, on[None], k.bad[None], given)
    if see == "main" or not k.apart.any():
        return ring, loop, glob, np.where(k.bad[:, None] | (given[0] > 0)[:, None], 0, np.where((k.hits == 1)[:, None], k.on[b.members], 1))[None]
    covered = np.maximum(ring[0, :, 1].numpy(), k.apart)
    reached = np.maximum(k.on, covered).astype(np.float32)
    rh, free = b.inc @ reached, (1 - k.bad) * (1 - given[0])
    for j, x in ((1, covered), (2, 1 - reached)):
        ring[0, :, j] = torch.from_numpy(np.asarray(x, np.float32))
    for j, x in ((4, free * (rh == 0)), (5, free * (rh == 1)), (6, free * (rh > 1)), (7, rh / (b.n - 1))):
        loop[0, :, j] = torch.from_numpy(np.asarray(x, np.float32))
    glob[0, 1] = float(reached.mean())
    glob[0, 2] += float(k.apart.sum() / (~k.on).sum())                          # the pieces' share of what was missing
    return ring, loop, glob, cand


@torch.no_grad()
def loop_map(net, k, passes=1, see="given"):
    """net.loop_map on nodes: after each pass but the last the most confident loops that fit are fixed."""
    b = board(k.n)
    given, score = np.zeros((1, b.nq), np.float32), np.full((b.nq, b.n - 1), -1e9)
    taken, parent = k.on.copy(), np.full(b.nr, -1, np.int32)                    # both by node, at its first 1-cycle
    for r in range(passes):
        ring, loop, glob, cand = view(k, given, see)
        p = net(b, ring, loop, glob)[0].numpy()
        live = cand[0] > 0
        score[live] = p[live] - 100.0 * r
        if r == passes - 1:
            break
        take = max(1, k.need // passes)
        best = np.where(live, p, -1e9)
        for i in np.argsort(-best, axis=None)[: 6 * take]:
            q, a = divmod(int(i), b.n - 1)
            if take == 0 or not live[q, a]:
                break
            mem = k.node[b.members[q]]
            rest = np.delete(mem, a)
            if given[0, q] == 0 and not taken[rest].any() and not closes_cycle(parent, mem[a], rest):
                parent[rest] = mem[a]
                given[0, q] = 1
                taken[rest] = True
                score[q, a] = 1e3 - 100.0 * r + p[q, a]
                take -= 1
    return score
