"""Message passing between 1-cycles and 2-cycles, a score for each possible next row, and a works-or-dead score.
Nothing depends on n: lengths are given as rows short of a full 2-cycle, so weights trained at n=6 run at n=7."""
import numpy as np
import torch
from torch import nn

from engine import board

WIDTH, ROUNDS = 48, 4


def encode(states):
    """arrays for a batch of states on the same board: 1-cycle features, 2-cycle features, global features"""
    b = states[0].b
    ring = np.zeros((len(states), b.nr, 7), np.float32)
    glob = np.zeros((len(states), 5), np.float32)
    part = np.zeros((len(states), b.nq), np.float32)
    for i, s in enumerate(states):
        ring[i, list(s.used), 0] = 1
        if s.after:
            ring[i, list(s.after), 1] = 1
        for k, r in enumerate(s.recent[::-1]):
            ring[i, list(r), 2 + k] = 1
        ring[i, b.cyc[s.x], 5] = 1
        if s.target >= 0:
            ring[i, b.cyc[s.target], 6] = 1
        part[i, list(s.part)] = 1
        glob[i] = s.rows / 10, s.need / 5, s.target < 0, len(s.used) / b.nr, s.rows == 1
    hit = ring[:, b.members, 0].mean(2)
    loop = np.stack([hit, part, (hit * (b.n - 1) >= 1.5).astype(np.float32), (hit == 0).astype(np.float32)], 2)
    return torch.from_numpy(ring), torch.from_numpy(loop.astype(np.float32)), torch.from_numpy(glob)


def encode_options(states, options):
    """flat arrays over all options of the batch"""
    b, m = states[0].b, states[0].b.n - 1
    N = sum(map(len, options))
    who, cover, last, loop = np.zeros(N, np.int64), np.zeros((N, m), np.int64), np.zeros(N, np.int64), np.zeros(N, np.int64)
    weight, feat, k = np.zeros((N, m), np.float32), np.zeros((N, 12), np.float32), 0
    for i, (s, opts) in enumerate(zip(states, options)):
        for j, d, rings, exits in opts:
            who[k], last[k], loop[k] = i, rings[-1], b.tc[exits[-1]]
            cover[k, :d], weight[k, :d] = rings, 1 / d
            feat[k, j] = 1
            feat[k, 6 + min(m - d, 4)] = 1
            feat[k, 11] = d / m
            k += 1
    return [torch.from_numpy(a) for a in (who, cover, weight, last, loop, feat)]


class RouteNet(nn.Module):
    def __init__(self, w=WIDTH, rounds=ROUNDS):
        super().__init__()
        self.ring_in, self.loop_in, self.glob_in = nn.Linear(7, w), nn.Linear(4, w), nn.Linear(5, w)
        self.to_loop = nn.ModuleList(nn.Sequential(nn.Linear(3 * w, w), nn.GELU(), nn.Linear(w, w)) for _ in range(rounds))
        self.to_ring = nn.ModuleList(nn.Sequential(nn.Linear(3 * w, w), nn.GELU(), nn.Linear(w, w)) for _ in range(rounds))
        self.nl, self.nr = nn.ModuleList(nn.LayerNorm(w) for _ in range(rounds)), nn.ModuleList(nn.LayerNorm(w) for _ in range(rounds))
        self.gate_x, self.gate_y = (nn.ModuleList(nn.Linear(w, w) for _ in range(rounds)) for _ in range(2))
        self.mix = {}
        self.pick = nn.Sequential(nn.Linear(4 * w + 12, 2 * w), nn.GELU(), nn.Linear(2 * w, 1))
        self.judge = nn.Sequential(nn.Linear(4 * w, w), nn.GELU(), nn.Linear(w, 1))

    def trunk(self, b, ring, loop, glob):
        if b.n not in self.mix:                               # row-normalised incidence matrices
            m = torch.zeros(b.nq, b.nr)
            m[torch.arange(b.nq)[:, None], torch.from_numpy(b.members).long()] = 1
            self.mix[b.n] = m / m.sum(1, keepdim=True), m.T / m.T.sum(1, keepdim=True)
        L, K = self.mix[b.n]
        g = self.glob_in(glob)
        x, y = self.ring_in(ring) + g[:, None], self.loop_in(loop) + g[:, None]
        for a, c, p, q, u, v in zip(self.to_loop, self.to_ring, self.nl, self.nr, self.gate_x, self.gate_y):
            y = p(y + a(torch.cat([y, L @ x, L @ torch.relu(u(x))], -1)))
            x = q(x + c(torch.cat([x, K @ y, K @ torch.relu(v(y))], -1)))
        return x, y, g

    def options(self, b, enc, opt):
        x, y, g = self.trunk(b, *enc)
        who, cover, weight, last, loop, feat = opt
        mean = (x[who[:, None], cover] * weight[..., None]).sum(1)
        return self.pick(torch.cat([mean, x[who, last], y[who, loop], g[who], feat], -1))[:, 0]

    def works(self, b, enc):
        x, y, _ = self.trunk(b, *enc)
        return self.judge(torch.cat([x.mean(1), x.amax(1), y.mean(1), y.amax(1)], -1))[:, 0]


def log_soft(logit, who, count):
    """log-softmax within each state"""
    top = torch.full((count,), -torch.inf).scatter_reduce(0, who, logit.detach(), "amax")
    z = torch.zeros(count).index_add(0, who, (logit - top[who]).exp())
    return logit - top[who] - z[who].log()


def scorer(net):
    @torch.no_grad()
    def f(items):
        out = []
        for k in range(0, len(items), 64):
            states, options = zip(*items[k:k + 64])
            opt = encode_options(states, options)
            lp = log_soft(net.options(states[0].b, encode(states), opt), opt[0], len(states))
            out += list(np.split(lp.numpy().astype(np.float64), np.cumsum([len(o) for o in options])[:-1]))
        return out
    return f
