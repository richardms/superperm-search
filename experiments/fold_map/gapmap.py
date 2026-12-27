"""The gap map: for a route with rows cut out, one pass gives for every 1-cycle the chance that the missing rows
visit it, and for every 2-cycle the chance that one of the missing rows lies in it. A beam search then fills the
gap by looking these numbers up, with no network call per row. States and legal moves are those of
experiments/route_net/engine.py, so the fills compare directly with the step-by-step network there."""
import sys
from pathlib import Path

import numpy as np
import torch
from torch import nn

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "route_net"))
import engine as E  # noqa: E402

WIDTH, ROUNDS = 64, 5


def features(s):
    """one gap (an engine State at its start) as arrays"""
    b = s.b
    ring = np.zeros((b.nr, 5), np.float32)
    after = list(s.after) if s.after else []
    before = list(s.used - set(after))
    ring[before, 0] = 1
    ring[after, 1] = 1
    ring[b.cyc[s.x], 2] = 1
    if s.target >= 0:
        ring[b.cyc[s.target], 3] = 1
    ring[:, 4] = 1 - ring[:, 0] - ring[:, 1]
    hit = (ring[:, 0] + ring[:, 1])[b.members].mean(1)
    part = np.zeros(b.nq, np.float32)
    part[list(s.part)] = 1
    loop = np.stack([hit, part, hit == 0, hit * (b.n - 1) >= 1.5], 1).astype(np.float32)
    glob = np.array([s.rows / 10, s.need / 5, s.target < 0, len(s.used) / b.nr, (s.rows * (b.n - 2) + s.need) / b.nr], np.float32)
    return ring, loop, glob


def fill_sets(s, fill):
    """1-cycles and 2-cycles used by a fill given as engine steps (join, length)"""
    rings, loops = [], []
    for a in fill:
        o = next(o for o in s.options() if o[:2] == a)
        rings += o[2]
        if o[1] >= 2:
            loops.append(s.b.tc[o[3][0]])
        s = s.step(o)
    return rings, loops


class GapNet(nn.Module):
    def __init__(self, w=WIDTH, rounds=ROUNDS):
        super().__init__()
        self.ring_in, self.loop_in, self.glob_in = nn.Linear(5, w), nn.Linear(4, w), nn.Linear(5, w)
        self.to_loop = nn.ModuleList(nn.Sequential(nn.Linear(4 * w, w), nn.GELU(), nn.Linear(w, w)) for _ in range(rounds))
        self.to_ring = nn.ModuleList(nn.Sequential(nn.Linear(4 * w, w), nn.GELU(), nn.Linear(w, w)) for _ in range(rounds))
        self.nl, self.nr = nn.ModuleList(nn.LayerNorm(w) for _ in range(rounds)), nn.ModuleList(nn.LayerNorm(w) for _ in range(rounds))
        self.ring_out = nn.Sequential(nn.Linear(w, w), nn.GELU(), nn.Linear(w, 1))
        self.loop_out = nn.Sequential(nn.Linear(w, w), nn.GELU(), nn.Linear(w, 1))
        self.mix = {}

    def forward(self, b, ring, loop, glob):
        if b.n not in self.mix:
            self.mix[b.n] = torch.from_numpy(b.members).long(), torch.from_numpy(b.at).long()
        mem, at = self.mix[b.n]
        g = self.glob_in(glob)[:, None]
        x, y = self.ring_in(ring) + g, self.loop_in(loop) + g
        for a, c, p, q in zip(self.to_loop, self.to_ring, self.nl, self.nr):
            xm = x[:, mem]
            y = p(y + a(torch.cat([y, xm.mean(2), xm.amax(2), g.expand(-1, y.shape[1], -1)], -1)))
            ym = y[:, at]
            x = q(x + c(torch.cat([x, ym.mean(2), ym.amax(2), g.expand(-1, x.shape[1], -1)], -1)))
        return self.ring_out(x)[..., 0], self.loop_out(y)[..., 0]


def scorer(net, loop_weight=1.0, extra=None, extra_weight=1.0):
    """A score function for engine.beam: one network pass per gap, kept by the gap's start; every later call is a
    lookup. A row scores the log-odds of its 1-cycles plus that of its 2-cycle. extra: another score function
    (the habit table) to add."""
    memo = {}

    @torch.no_grad()
    def table(s):
        if not s.done:
            ring, loop, glob = features(s)
            r, q = net(s.b, torch.from_numpy(ring)[None], torch.from_numpy(loop)[None], torch.from_numpy(glob)[None])
            memo.clear()
            memo["t"] = (r[0].numpy().astype(np.float64), q[0].numpy().astype(np.float64))
        return memo["t"]

    def f(items):
        out = []
        add = extra(items) if extra else None
        for i, (s, opts) in enumerate(items):
            r, q = table(s)
            v = np.array([r[list(o[2])].sum() + (loop_weight * q[s.b.tc[o[3][0]]] if o[1] >= 2 else 0.0) for o in opts])
            out.append(v + extra_weight * add[i] if extra else v)
        return out
    return f
