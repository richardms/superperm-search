"""A small message-passing network that predicts whether a kernel can be completed.

The graph is bipartite and the same for every kernel of a given n: 1-cycles on
one side, 2-cycles on the other, an edge when a 2-cycle holds a 1-cycle. A
kernel only changes the node inputs (is this 1-cycle in the kernel? may this
2-cycle be used?). Messages only flow through usable 2-cycles, so the network
sees exactly the problem the solver sees. Nothing in it depends on n, so a
network trained at n=6 can be run at n=7.
"""
from __future__ import annotations

import numpy as np
import torch
from torch import nn

from ..kernel import tables
from .features import membership


def graph_index(n: int, device="cpu"):
    """(members (T, n-1), holders (C, n)) as long tensors: the bipartite graph as index lists."""
    t = tables(n)
    members = torch.tensor(t.tc_cycles, dtype=torch.long)
    order = np.argsort(t.tc_cycles.ravel(), kind="stable")
    holders = torch.tensor((order // (n - 1)).reshape(t.n_cycles, -1), dtype=torch.long)
    return members.to(device), holders.to(device)


def graph_inputs(in_kernel: np.ndarray, usable: np.ndarray, n: int):
    """Per-node input features. Returns (cycle feats (C, 3), two-cycle feats (T, 3))."""
    m = membership(n)
    k_members = m @ in_kernel.astype(np.float32)               # kernel 1-cycles in each 2-cycle
    deg = (m * usable[:, None]).sum(0)                         # usable 2-cycles at each 1-cycle
    cyc = np.stack([in_kernel, ~in_kernel, deg / (n - 1)], 1).astype(np.float32)
    tc = np.stack([usable, usable & (k_members == 1), usable & (k_members == 0)], 1).astype(np.float32)
    return cyc, tc


class Layer(nn.Module):
    def __init__(self, h):
        super().__init__()
        self.to_tc = nn.Sequential(nn.Linear(2 * h, h), nn.SiLU(), nn.Linear(h, h))
        self.to_cyc = nn.Sequential(nn.Linear(3 * h, h), nn.SiLU(), nn.Linear(h, h))
        self.norm_c = nn.LayerNorm(h)
        self.norm_t = nn.LayerNorm(h)

    def forward(self, hc, ht, G, usable, n):
        # G = (members (T, n-1), holders (C, n)): which 1-cycles each 2-cycle holds, and which
        # 2-cycles hold each 1-cycle. hc: (B, C, h); ht: (B, T, h); usable: (B, T, 1)
        members, holders = G
        msg_t = hc[:, members].sum(2) / (n - 1)
        ht = self.norm_t(ht + self.to_tc(torch.cat([ht, msg_t], -1)))
        u = ht * usable
        mean_c = u[:, holders].sum(2) / (n - 1)
        max_c = u.relu()[:, holders].sum(2) / (n - 1)          # cheap stand-in for a max: sum of positives
        hc = self.norm_c(hc + self.to_cyc(torch.cat([hc, mean_c, max_c], -1)))
        return hc, ht


class CompletionNet(nn.Module):
    def __init__(self, hidden: int = 64, layers: int = 6):
        super().__init__()
        self.in_c = nn.Linear(3, hidden)
        self.in_t = nn.Linear(3, hidden)
        self.layers = nn.ModuleList(Layer(hidden) for _ in range(layers))
        self.head = nn.Sequential(nn.Linear(4 * hidden, hidden), nn.SiLU(), nn.Linear(hidden, 1))

    def forward(self, cyc, tc, G, n):
        """cyc: (B, C, 3), tc: (B, T, 3), G: graph_index(n) on the same device. Returns logits (B,)."""
        usable = tc[..., :1]
        hc, ht = self.in_c(cyc), self.in_t(tc)
        for layer in self.layers:
            hc, ht = layer(hc, ht, G, usable, n)
        outside = cyc[..., 1:2]
        n_out = outside.sum(1).clamp(min=1)
        mean_out = (hc * outside).sum(1) / n_out
        max_out = (hc * outside - 1e4 * (1 - outside)).max(1).values
        n_use = usable.sum(1).clamp(min=1)
        mean_t = (ht * usable).sum(1) / n_use
        max_t = (ht * usable - 1e4 * (1 - usable)).max(1).values
        return self.head(torch.cat([mean_out, max_out, mean_t, max_t], -1)).squeeze(-1)


def hand_features(in_kernel: np.ndarray, usable: np.ndarray, n: int) -> np.ndarray:
    """Simple summary numbers for a logistic-regression baseline (all scale-free)."""
    m = membership(n)
    out = ~in_kernel
    deg = (m * usable[:, None]).sum(0)[out]
    k_members = m @ in_kernel.astype(np.float32)
    need = out.sum() / (n - 2)
    return np.array([
        in_kernel.mean(), usable.mean(), (deg == 0).mean() if len(deg) else 0, (deg == 1).mean() if len(deg) else 0,
        (deg == 2).mean() if len(deg) else 0, deg.mean() / (n - 1) if len(deg) else 0,
        (usable & (k_members == 1)).sum() / max(need, 1) / (n - 1), usable.sum() / max(need, 1) / (n - 1) ** 2,
    ], dtype=np.float32)
