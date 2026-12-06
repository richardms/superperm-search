"""What a completion depends on, as arrays.

Whether a kernel can be completed depends only on two masks over a structure
fixed for each n: which 1-cycles the kernel covers, and which 2-cycles may be
added whole (not clashing with a kernel exit, and holding at most one kernel
1-cycle). The 2-cycle/1-cycle membership is the same for every kernel, so a
batch of kernels is a batch of masks on one shared bipartite graph.
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np

from ..kernel import Kernel, make_kernel, tables


@lru_cache(maxsize=None)
def membership(n: int) -> np.ndarray:
    """(2-cycles, 1-cycles) 0/1 matrix: which 1-cycles each 2-cycle holds."""
    t = tables(n)
    m = np.zeros((t.n_two_cycles, t.n_cycles), dtype=np.float32)
    rows = np.repeat(np.arange(t.n_two_cycles), n - 1)
    m[rows, t.tc_cycles.ravel()] = 1.0
    return m


def masks(kernel: Kernel) -> tuple[np.ndarray, np.ndarray]:
    """(in_kernel over 1-cycles, usable over 2-cycles), both bool."""
    t = tables(kernel.n)
    in_kernel = np.zeros(t.n_cycles, dtype=bool)
    in_kernel[kernel.cycles] = True
    usable = np.ones(t.n_two_cycles, dtype=bool)
    usable[kernel.forbidden] = False
    usable &= in_kernel[t.tc_cycles].sum(1) <= 1
    return in_kernel, usable


def kernel_masks(digits: str, n: int, start: int = 0):
    k = make_kernel(digits, start, n)
    return None if k is None else masks(k)


def quick_infeasible(in_kernel: np.ndarray, usable: np.ndarray, n: int) -> str | None:
    """Cheap necessary conditions. Returns the reason a kernel cannot be completed, or None if it passes.

    Every outside 1-cycle needs a usable 2-cycle; the counts must work out; and the
    usable 2-cycles must connect everything to the kernel.
    """
    t = tables(n)
    outside = ~in_kernel
    if outside.sum() % (n - 2):
        return "count"
    m = membership(n)[usable]
    if (m[:, outside].sum(0) == 0).any():
        return "uncovered"
    reach = in_kernel.copy()
    rows = t.tc_cycles[usable]
    while True:
        hit = reach[rows].any(1)
        new = reach.copy()
        new[rows[hit].ravel()] = True
        if (new == reach).all():
            break
        reach = new
    if not reach.all():
        return "disconnected"
    return None
