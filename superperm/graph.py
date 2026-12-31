"""The overlap graph: n! nodes, edge weight = characters added going from one permutation to the next."""
from __future__ import annotations

from functools import lru_cache

import numpy as np

from .perms import all_perms


@lru_cache(maxsize=None)
def overlap_graph(n: int = 7) -> np.ndarray:
    """(n!, n!) uint8 matrix W, where W[a, b] is the cost of visiting b straight after a.

    W[a, b] is the smallest k in 1..n such that the last n-k symbols of a equal the
    first n-k symbols of b, so appending the last k symbols of b to a string ending
    in a makes it end in b. k = n means no overlap at all. The diagonal is n: a
    route never needs to go from a permutation to itself.

    Each row holds exactly k! edges of weight k for k = 1..n-1 (1, 2, 6, 24, 120, 720
    for n = 7), and the rest are weight n.

    The matrix takes (n!)**2 bytes: 25 MB for n = 7, 1.6 GB for n = 8, and too much from n = 9 on.
    """
    perms = all_perms(n).astype(np.int64)
    total = len(perms)
    W = np.full((total, total), n, dtype=np.uint8)
    # Go from large k to small so the smallest matching k is the one that sticks.
    for k in range(n - 1, 0, -1):
        m = n - k                                   # overlap length
        weights = n ** np.arange(m - 1, -1, -1, dtype=np.int64)
        suffix = perms[:, k:] @ weights             # code of a's last m symbols
        prefix = perms[:, :m] @ weights             # code of b's first m symbols
        # Group b by prefix code, then for each a write k across the matching group.
        order = np.argsort(prefix, kind="stable")
        sorted_prefix = prefix[order]
        lo = np.searchsorted(sorted_prefix, suffix, side="left")
        hi = np.searchsorted(sorted_prefix, suffix, side="right")
        counts = hi - lo
        rows = np.repeat(np.arange(total), counts)
        offsets = np.arange(counts.sum()) - np.repeat(np.cumsum(counts) - counts, counts)
        cols = order[np.repeat(lo, counts) + offsets]
        W[rows, cols] = k
    np.fill_diagonal(W, n)
    W.setflags(write=False)
    return W


def overlap_graph_torch(n: int = 7, device=None):
    """The overlap matrix as a uint8 torch tensor (25 MB for n = 7) on the given device."""
    import torch

    return torch.from_numpy(overlap_graph(n).copy()).to(device)


def route_lengths_torch(routes, W):
    """String length of each route in a batch.

    routes: integer tensor of shape (..., L) of permutation indices; W from overlap_graph_torch.
    Returns an int64 tensor of shape (...): n + the sum of edge weights along each route.
    """
    import torch

    n = int(W.max())
    steps = W[routes[..., :-1].long(), routes[..., 1:].long()]
    return steps.sum(dim=-1, dtype=torch.int64) + n
