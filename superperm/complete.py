"""Completing a kernel: find whole 2-cycles that join every 1-cycle to it without waste.

Think of the 1-cycles as points. The kernel's 1-cycles start as one group and
every other 1-cycle as a group of its own. A 2-cycle may be added only if its
n-1 1-cycles lie in n-1 different groups, which it then merges into one. If
(remaining 1-cycles) / (n-2) such additions bring everything into a single
group, the kernel and the 2-cycles build a superpermutation with
excess = standard - score / (n-2), where standard is 143 for n = 7.

The search is a randomised greedy with restarts: always work on the group with
the fewest usable 2-cycles left, and give up on an attempt as soon as some
group has none.
"""
from __future__ import annotations

import numpy as np

from .kernel import Kernel, build_route, tables


def try_complete(kernel: Kernel, rng: np.random.Generator, greedy: float = 1.0):
    """One randomised attempt. Returns (list of 2-cycle numbers, number of groups left); 1 group = success."""
    t = tables(kernel.n)
    members = t.tc_cycles                              # (T, n-1)
    group = np.arange(t.n_cycles)
    group[kernel.cycles] = kernel.cycles[0]
    allowed = np.ones(t.n_two_cycles, dtype=bool)
    allowed[kernel.forbidden] = False
    chosen: list[int] = []
    groups_left = t.n_cycles - len(kernel.cycles) + 1
    noise = rng.random(t.n_cycles)
    while groups_left > 1:
        g = np.sort(group[members], axis=1)
        live = allowed & (g[:, 1:] != g[:, :-1]).all(axis=1)
        if not live.any():
            return chosen, groups_left
        # usable 2-cycles per group
        counts = np.bincount(group[members[live]].ravel(), minlength=t.n_cycles)
        present = np.bincount(group, minlength=t.n_cycles) > 0
        if (counts[present] == 0).any():
            return chosen, groups_left                # some group can no longer be joined
        key = np.where(present, counts + greedy * 0 + noise, np.inf)
        target = int(np.argmin(key))                   # the most constrained group (ties broken at random)
        options = np.flatnonzero(live & (group[members] == target).any(axis=1))
        pick = int(rng.choice(options))
        merged = group[members[pick]]
        group[np.isin(group, merged)] = merged[0]
        allowed[pick] = False
        chosen.append(pick)
        groups_left -= kernel.n - 2
    return chosen, groups_left


def complete(kernel: Kernel, attempts: int = 1000, seed: int = 0):
    """Try to complete a kernel. Returns (route, 2-cycles) for the first success, else (None, best partial)."""
    rng = np.random.default_rng(seed)
    best = None
    for _ in range(attempts):
        chosen, left = try_complete(kernel, rng)
        if left == 1:
            route = build_route(kernel, chosen)
            if route is not None:
                return route, chosen
        if best is None or left < best[1]:
            best = (chosen, left)
    return None, best
