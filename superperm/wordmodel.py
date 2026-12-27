"""A small causal transformer over words, for guiding the word search (CPU-sized)."""
from __future__ import annotations

import math
from typing import Sequence

import torch
import torch.nn as nn
import torch.nn.functional as F

from .wordgen import Word


class Vocab:
    def __init__(self, words: Sequence[Word]):
        self.words = sorted(set(words))
        self.index = {w: i + 2 for i, w in enumerate(self.words)}   # 0 = pad, 1 = end
        self.size = len(self.words) + 2

    def encode(self, seq: Sequence[Word]) -> list[int]:
        return [self.index[w] for w in seq] + [1]


class WordTransformer(nn.Module):
    def __init__(self, vocab_size: int, d: int = 128, layers: int = 4, heads: int = 4, max_len: int = 200):
        super().__init__()
        self.tok = nn.Embedding(vocab_size, d)
        self.pos = nn.Embedding(max_len, d)
        layer = nn.TransformerEncoderLayer(d, heads, 4 * d, dropout=0.0, batch_first=True, norm_first=True)
        self.enc = nn.TransformerEncoder(layer, layers)
        self.norm = nn.LayerNorm(d)
        self.out = nn.Linear(d, vocab_size)
        self.max_len = max_len

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """x: (B, T) ids. Returns (B, T, V) logits; position t predicts token t+1."""
        T = x.shape[1]
        h = self.tok(x) + self.pos(torch.arange(T, device=x.device))
        mask = torch.triu(torch.full((T, T), float("-inf"), device=x.device), 1)
        return self.out(self.norm(self.enc(h, mask=mask)))


def train(model: WordTransformer, data: list[list[int]], epochs: int, batch: int = 64, lr: float = 3e-4,
          seed: int = 0, log=print, val: list[list[int]] | None = None) -> None:
    g = torch.Generator().manual_seed(seed)
    T = max(len(s) for s in data + (val or []))
    X = torch.zeros(len(data), T, dtype=torch.long)
    for i, s in enumerate(data):
        X[i, :len(s)] = torch.tensor(s)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    steps = epochs * math.ceil(len(data) / batch)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, lr, total_steps=steps, pct_start=0.1)
    for ep in range(epochs):
        perm = torch.randperm(len(data), generator=g)
        tot = 0.0
        model.train()
        for k in range(0, len(data), batch):
            xb = X[perm[k:k + batch]]
            logits = model(xb[:, :-1])
            loss = F.cross_entropy(logits.reshape(-1, logits.shape[-1]), xb[:, 1:].reshape(-1), ignore_index=0)
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            tot += loss.item() * len(xb)
        msg = f"epoch {ep + 1}: train loss/word {tot / len(data):.4f}"
        if val:
            msg += f"  held-out bits/string {bits_per_string(model, val):.1f}"
        log(msg)


@torch.no_grad()
def bits_per_string(model: WordTransformer, seqs: list[list[int]]) -> float:
    model.eval()
    T = max(len(s) for s in seqs)
    X = torch.zeros(len(seqs), T, dtype=torch.long)
    for i, s in enumerate(seqs):
        X[i, :len(s)] = torch.tensor(s)
    logits = model(X[:, :-1])
    nll = F.cross_entropy(logits.reshape(-1, logits.shape[-1]), X[:, 1:].reshape(-1), ignore_index=0, reduction="sum")
    return nll.item() / math.log(2) / len(seqs)
