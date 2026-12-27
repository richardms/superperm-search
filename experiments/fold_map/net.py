"""The loop map: one pass over the whole kernel gives, for every 2-cycle and each of its 1-cycles, the chance that
the 2-cycle is a pure loop hanging from that 1-cycle.
Messages go between 1-cycles and the 2-cycles that hold them, so relabelled kernels are the same input and nothing
depends on n. Loops already decided can be given as input, which lets the map be refined in several passes."""
import numpy as np
import torch
from torch import nn

from common import board, closes_cycle

WIDTH, ROUNDS = 64, 5


def encode(b, on, bad, given):
    """on (B, 1-cycles), bad (B, 2-cycles), given (B, 2-cycles) as 0/1 arrays -> ring, loop, global features and
    the mask of (2-cycle, hanging place) pairs still to be judged"""
    on, bad, given = (np.asarray(a, np.float32) for a in (on, bad, given))
    m = b.n - 1
    covered = np.minimum((given @ b.inc), 1.0) * (1 - on)                 # brought in by a given loop
    reached = np.maximum(on, covered)
    kh, rh = on @ b.inc.T, reached @ b.inc.T                               # per 2-cycle: 1-cycles on the kernel / reached
    free = (1 - bad) * (1 - given)
    ring = np.stack([on, covered, 1 - reached], 2)
    loop = np.stack([kh == 0, kh == 1, bad, given, free * (rh == 0), free * (rh == 1), free * (rh > 1), rh / m, kh / m], 2).astype(np.float32)
    glob = np.stack([on.mean(1), reached.mean(1), given.sum(1) / np.maximum(1, (1 - on).sum(1) / (b.n - 2))], 1)
    cand = free[:, :, None] * np.where((kh == 1)[:, :, None], on[:, b.members], 1.0)
    return torch.from_numpy(ring), torch.from_numpy(loop), torch.from_numpy(glob.astype(np.float32)), cand.astype(np.float32)


class MapNet(nn.Module):
    def __init__(self, w=WIDTH, rounds=ROUNDS):
        super().__init__()
        self.ring_in, self.loop_in, self.glob_in = nn.Linear(3, w), nn.Linear(9, w), nn.Linear(3, w)
        self.to_loop = nn.ModuleList(nn.Sequential(nn.Linear(4 * w, w), nn.GELU(), nn.Linear(w, w)) for _ in range(rounds))
        self.to_ring = nn.ModuleList(nn.Sequential(nn.Linear(4 * w, w), nn.GELU(), nn.Linear(w, w)) for _ in range(rounds))
        self.nl, self.nr = nn.ModuleList(nn.LayerNorm(w) for _ in range(rounds)), nn.ModuleList(nn.LayerNorm(w) for _ in range(rounds))
        self.out = nn.Sequential(nn.Linear(2 * w, w), nn.GELU(), nn.Linear(w, 1))
        self.mix = {}

    def forward(self, b, ring, loop, glob):
        if b.n not in self.mix:
            self.mix[b.n] = torch.from_numpy(b.members).long(), torch.from_numpy(b.at).long()
        mem, at = self.mix[b.n]                               # 1-cycles of each 2-cycle, 2-cycles at each 1-cycle
        g = self.glob_in(glob)[:, None]
        x, y = self.ring_in(ring) + g, self.loop_in(loop) + g
        for a, c, p, q in zip(self.to_loop, self.to_ring, self.nl, self.nr):
            xm = x[:, mem]
            y = p(y + a(torch.cat([y, xm.mean(2), xm.amax(2), g.expand(-1, y.shape[1], -1)], -1)))
            ym = y[:, at]
            x = q(x + c(torch.cat([x, ym.mean(2), ym.amax(2), g.expand(-1, x.shape[1], -1)], -1)))
        return self.out(torch.cat([y[:, :, None].expand(-1, -1, mem.shape[1], -1), x[:, mem]], -1))[..., 0]


def prepare(b):
    if not hasattr(b, "inc"):
        inc = np.zeros((b.nq, b.nr), np.float32)
        inc[np.arange(b.nq)[:, None], b.members] = 1
        b.inc = inc
        at = [[] for _ in range(b.nr)]
        for q, m in enumerate(b.members):
            for c in m:
                at[int(c)].append(q)
        b.at = np.array(at)
    return b


@torch.no_grad()
def loop_map(net, k, passes=1):
    """Score per (2-cycle, hanging place) for the solver, higher first. With several passes, the most confident
    loops that still fit are fixed after each pass (an equal share of the loops needed each time) and the rest is
    predicted again."""
    b = prepare(board(k.n))
    on, bad = k.on[None], k.bad[None]
    given = np.zeros((1, b.nq), np.float32)
    score = np.full((b.nq, b.n - 1), -1e9)
    taken = k.on.copy()                                       # on the kernel or brought in by a fixed loop
    parent = np.full(b.nr, -1, dtype=np.int32)
    for r in range(passes):
        ring, loop, glob, cand = encode(b, on, bad, given)
        p = net(b, ring, loop, glob)[0].numpy()
        live = cand[0] > 0
        score[live] = p[live] - 100.0 * r                     # earlier passes rank above later ones
        if r == passes - 1:
            break
        take = max(1, k.need // passes)
        best = np.where(live, p, -1e9)
        for i in np.argsort(-best, axis=None)[: 6 * take]:
            q, a = divmod(int(i), b.n - 1)
            if take == 0 or not live[q, a]:
                break
            mem = b.members[q]
            rest = np.delete(mem, a)
            if given[0, q] == 0 and not taken[rest].any():
                if closes_cycle(parent, mem[a], rest):
                    continue
                parent[rest] = mem[a]
                given[0, q] = 1
                taken[rest] = True
                score[q, a] = 1e3 - 100.0 * r + p[q, a]
                take -= 1
    return score
