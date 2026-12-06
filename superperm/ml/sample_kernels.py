"""Random long kernels with no symmetry: depth-first search in random order with restarts.

Plain random walks over digits dead-end after 5-12 digits at n=7, so we use
depth-first search with backtracking, a random digit order at each node (the
top digit first with probability top_first), and a node budget per restart.
Exhaustive search stalls around 64 rows at n=7; this samples beyond that.
"""
from __future__ import annotations

import random

from ..kernel_search import _pieces


def random_kernels(n: int, count: int, min_score: int, max_digits: int = 40, top_first: float = 0.7,
                   nodes_per_restart: int = 20000, per_restart: int = 5, seed: int = 0, min_digits: int = 1):
    """Yield up to `count` distinct (score, digits) with score >= min_score and score % (n-2) == 0."""
    pieces, w3 = _pieces(n)
    rng = random.Random(seed)
    seen: set[str] = set()
    top = n - 1

    def restart():
        found, nodes, digits = 0, 0, []

        def rec(entry, visited, score):
            nonlocal found, nodes
            order = list(range(1, top + 1))
            rng.shuffle(order)
            if rng.random() < top_first:
                order.remove(top)
                order.insert(0, top)
            for d in order:
                if found >= per_restart or nodes >= nodes_per_restart:
                    return
                if score + d - (n - 2) + (max_digits - len(digits) - 1) < min_score:
                    continue
                p = pieces[entry][d]
                if p is None or p[0] & visited:
                    continue
                nodes += 1
                digits.append(d)
                s = score + d - (n - 2)
                if s >= min_score and s % (n - 2) == 0 and len(digits) >= min_digits:
                    k = "".join(map(str, digits))
                    if k not in seen:
                        seen.add(k)
                        found += 1
                        yield s, k
                if len(digits) < max_digits:
                    yield from rec(w3[p[1]], visited | p[0], s)
                digits.pop()

        yield from rec(0, 0, 0)

    restarts = 0
    while len(seen) < count and restarts < count * 50:
        restarts += 1
        for item in restart():
            yield item
            if len(seen) >= count:
                return
