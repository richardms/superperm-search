"""Kernel-and-tree structure of a superpermutation (after Robin Houston and Greg Egan).

Seen at the level of 1-cycles, the known short strings are all built the same way:

- A **kernel**: a chain of pieces, each piece being d consecutive 1-cycles of one
  2-cycle joined by its weight-2 edges (written as the digit d, 1..n-1), with a
  weight-3 edge from each piece to the next (or a weight-4 edge, which counts
  as an extra digit).
  Score = (1-cycles covered) - (n-2) * (number of digits and weight-4 edges).
- A **tree** of whole 2-cycles hung off the kernel. Each shares exactly one
  1-cycle with what is already there and brings n-2 new ones. Its ring of n-1
  weight-2 edges is used in full: the route leaves the shared 1-cycle part-way
  through, goes round the ring and comes back to finish it. That return is one
  re-entry.

Counting waste for n = 7: each weight-3 edge costs one, each tree 2-cycle costs
one, so with D digits covering c 1-cycles

    excess = (D - 1) + (720 - c) / 5 = 143 - score / 5.

Egan's 5,906 strings have score 10 (excess 141). A 5,905 string of this form
needs a kernel of score 15 or more and a tree that completes it.
"""
from __future__ import annotations

import math
from collections import Counter, defaultdict
from dataclasses import dataclass

from .analysis import Analysis, analyse, one_cycle_ids
from .perms import all_perms


@dataclass(frozen=True)
class Structure:
    n: int
    length: int
    excess: int
    kernel_digits: tuple[int, ...]        # in route order of first appearance
    kernel_two_cycles: tuple[tuple, ...]  # the 2-cycle of each digit
    kernel_one_cycles: frozenset[int]
    tree_two_cycles: tuple[tuple, ...]
    heavy_jumps: dict[int, int]           # weight -> count, for weights >= 3
    is_tree: bool                         # kernel + tree 2-cycles form a spanning tree over all 1-cycles
    problems: tuple[str, ...]             # anything that does not fit the kernel-and-tree form

    @property
    def score(self) -> int:
        breaks = self.heavy_jumps.get(4, 0)      # a weight-4 edge between pieces counts as an extra digit
        return len(self.kernel_one_cycles) - (self.n - 2) * (len(self.kernel_digits) + breaks)

    @property
    def predicted_excess(self) -> float:
        """What the kernel-and-tree formula says the excess should be."""
        n = self.n
        standard = math.factorial(n - 1) // (n - 2) - 1      # excess of a pure tree from a full 2-cycle: 143
        return standard - self.score / (n - 2)

    def kernel_string(self) -> str:
        return "".join(map(str, self.kernel_digits))


def two_cycle_members(two_cycle: tuple, n: int = 7) -> list[int]:
    """The n-1 1-cycles (as 1-cycle ids) of a 2-cycle, in ring order."""
    from .perms import rank
    hop, rest = two_cycle
    ids = one_cycle_ids(n)
    out = []
    for i in range(n - 1):
        cyc = list(rest)
        cyc.insert(i + 1, hop)                 # hop sits after rest[i] in the cyclic order
        out.append(int(ids[rank(cyc, n)]))
    return out


def structure(string_or_analysis, n: int = 7) -> Structure:
    a: Analysis = string_or_analysis if isinstance(string_or_analysis, Analysis) else analyse(string_or_analysis, n)
    n = a.n
    perms, ids = all_perms(n), one_cycle_ids(n)
    problems = []

    # 1-cycles joined by each used weight-2 edge, grouped by 2-cycle, in route order
    edges_of: dict[tuple, list[tuple[int, int]]] = defaultdict(list)
    order: list[tuple] = []
    for j in a.jumps:
        if j.weight != 2:
            continue
        if j.two_cycle not in edges_of:
            order.append(j.two_cycle)
        edges_of[j.two_cycle].append((int(ids[a.route[j.position]]), int(ids[a.route[j.position + 1]])))

    kernel_digits, kernel_tcs, tree_tcs = [], [], []
    kernel_cycles: set[int] = set()
    for tc in order:
        used = edges_of[tc]
        touched = {c for e in used for c in e}
        if len(set(used)) != len(used):
            problems.append(f"2-cycle {tc} has a repeated edge")
        if len(used) == n - 1:
            tree_tcs.append(tc)
        else:
            if len(touched) != len(used) + 1:
                problems.append(f"2-cycle {tc}: {len(used)} edges used but they do not form one arc")
            kernel_digits.append(len(touched))
            kernel_tcs.append(tc)
            if kernel_cycles & touched:
                problems.append(f"kernel piece {tc} overlaps an earlier piece")
            kernel_cycles |= touched

    # 1-cycles never touched by a weight-2 edge are kernel pieces of one 1-cycle (digit 1)
    touched_all = {c for used in edges_of.values() for e in used for c in e}
    lonely = sorted(set(a.run_cycle.tolist()) - touched_all)
    for c in lonely:
        kernel_digits.append(1)
        kernel_tcs.append(None)
        kernel_cycles.add(c)

    # tree check with union-find: the kernel is one blob; each tree 2-cycle must join n-1 separate components
    parent = {c: c for c in set(ids.tolist())}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    is_tree = True
    blob = sorted(kernel_cycles)
    for c in blob[1:]:
        parent[find(c)] = find(blob[0])
    for tc in tree_tcs:
        members = two_cycle_members(tc, n)
        roots = {find(c) for c in members}
        if len(roots) != len(members):
            is_tree = False
        first = find(members[0])
        for c in members[1:]:
            parent[find(c)] = first
    if len({find(c) for c in parent}) != 1:
        is_tree = False
    heavy = dict(sorted(Counter(j.weight for j in a.jumps if j.weight > 2).items()))
    if any(w > 4 for w in heavy):
        problems.append("has jumps heavier than 4, which the kernel notation does not describe")
    return Structure(n, a.length, a.excess, tuple(kernel_digits), tuple(kernel_tcs), frozenset(kernel_cycles),
                     tuple(tree_tcs), heavy, is_tree, tuple(problems))
