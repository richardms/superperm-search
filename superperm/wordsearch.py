"""Model-guided depth-first search over words, and simple word models.

`search` walks the word tree with a `Builder`. At each node the legal words are
ordered by the model's log-probability plus Gumbel noise (so repeated runs
explore different branches while still preferring likely words), and the walk
backtracks when a node has no legal word left. One node = one word pushed.
"""
from __future__ import annotations

import math
import random
from collections import Counter, defaultdict
from typing import Callable, Sequence

from .wordgen import Builder, Word

Model = Callable[[Sequence[Word]], dict[Word, float]]   # history -> log-prob per candidate word


class UniformModel:
    def __init__(self, vocab: Sequence[Word]):
        self.vocab = list(vocab)

    def __call__(self, hist):
        return {w: 0.0 for w in self.vocab}


class NGramModel:
    """Interpolated n-gram over words: p_k = (count + alpha * p_{k-1}) / (N + alpha)."""

    def __init__(self, seqs: Sequence[Sequence[Word]], order: int, alpha: float = 1.0,
                 vocab: Sequence[Word] | None = None):
        self.order = order
        self.alpha = alpha
        self.tabs = [defaultdict(Counter) for _ in range(order + 1)]
        v = set(vocab or ())
        for s in seqs:
            s = list(s)
            v.update(s[1:])
            for i in range(1, len(s)):
                for k in range(min(order, i) + 1):
                    self.tabs[k][tuple(s[i - k:i])][s[i]] += 1
        self.vocab = sorted(v)
        self.first = Counter(s[0] for s in seqs)

    def __call__(self, hist):
        hist = tuple(hist)
        p = {w: 1.0 / len(self.vocab) for w in self.vocab}
        for k in range(min(self.order, len(hist)) + 1):
            cnt = self.tabs[k].get(hist[len(hist) - k:])
            if not cnt:
                break
            tot = sum(cnt.values())
            p = {w: (cnt.get(w, 0) + self.alpha * p[w]) / (tot + self.alpha) for w in self.vocab}
        return {w: math.log(q) for w, q in p.items()}


def search(model: Model, n: int, budget: int, first: Word, max_nodes: int,
           rng: random.Random, temperature: float = 1.0):
    """Returns (string or None, nodes used, deepest permutation count reached)."""
    b = Builder(n, budget)
    if not b.push(first):
        return None, 0, 0
    hist: list[Word] = [first]
    stack: list[list[Word]] = []
    nodes = 1
    best = len(b.seen)
    if b.done:
        return b.string(), nodes, best

    def children():
        lp = model(hist)
        scored = []
        for w, l in lp.items():
            u = rng.random()
            g = -math.log(-math.log(u + 1e-300) + 1e-300)
            scored.append((l + temperature * g, w))
        scored.sort()                       # ascending: pop() takes the best
        return [w for _, w in scored]

    stack.append(children())
    while stack and nodes < max_nodes:
        cand = stack[-1]
        pushed = False
        while cand:
            w = cand.pop()
            if b.push(w):
                pushed = True
                hist.append(w)
                nodes += 1
                break
        if not pushed:
            stack.pop()
            if b.depth > 1:
                b.pop()
                hist.pop()
            else:
                break
            continue
        if len(b.seen) > best:
            best = len(b.seen)
        if b.done:
            return b.string(), nodes, best
        stack.append(children())
    return None, nodes, best
