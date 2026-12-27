"""Exact stored-word spelling routes for a region novelty search (#197).

The novelty unit is a word (up to the caller's chosen equivalences), not
necessarily its permutation order of first occurrence.  Enumerate every
Hamiltonian permutation order that renders the labelled word via minimum
overlaps.  Test those orders against the actual fixed fragments and join cap.
No SAT solver, search state or corpus mutation is involved.
"""
from collections import defaultdict
from itertools import product
from math import factorial


def _weight(p: str, q: str) -> int:
    n = len(p)
    return next((k for k in range(1, n) if p[k:] == q[:n-k]), n)


def spelling_routes(word: str, n: int):
    """Yield all exact minimum-overlap Hamiltonian spellings of a labelled word.

    Each selected position represents the occurrence at which the route
    finishes appending that permutation.  It is not necessarily the first
    occurrence.  A valid selection starts at zero, ends at len(word)-n,
    and its consecutive position gaps equal the minimum-overlap weights.

    Cost is proportional to the product of occurrence multiplicities of
    repeated permutations; this is an exact generator, not a bounded search.
    The caller must exhaust it before claiming completeness.  Apply symbol
    renamings and reversal separately; they preserve weights.
    """
    if n < 1 or len(set(word)) != n:
        raise ValueError("word must use exactly n symbols")
    positions = defaultdict(list)
    for i in range(len(word) - n + 1):
        p = word[i:i+n]
        if len(set(p)) == n:
            positions[p].append(i)
    if len(positions) != factorial(n):
        raise ValueError("word is not a superpermutation")
    fixed = [(xs[0], p) for p, xs in positions.items() if len(xs) == 1]
    repeated = [(p, xs) for p, xs in positions.items() if len(xs) > 1]
    for choice in product(*(xs for _, xs in repeated)):
        selected = sorted(fixed + [(i, p) for i, (p, _) in zip(choice, repeated)])
        if selected[0][0] != 0 or selected[-1][0] != len(word) - n:
            continue
        if all(j-i == _weight(p, q) for (i, p), (j, q) in zip(selected, selected[1:])):
            yield tuple(p for _, p in selected)


def fragment_order(route, fragments, max_join: int):
    """Return the node order expressing route, or None if unreachable.

    Fragments must partition the permutations, in their fixed internal orders.
    A freed permutation is a singleton fragment.  The cap applies only to
    joins between fragments, not their retained internal steps.
    """
    route = tuple(route)
    fragments = tuple(tuple(f) for f in fragments)
    if not route or not fragments or any(not f for f in fragments):
        raise ValueError("nonempty route and fragments required")
    flat = [p for f in fragments for p in f]
    if len(flat) != len(set(flat)) or len(route) != len(flat) or set(route) != set(flat):
        raise ValueError("fragments must partition the route")
    by_start = {f[0]: i for i, f in enumerate(fragments)}
    order = []
    i = 0
    while i < len(route):
        j = by_start.get(route[i])
        if j is None:
            return None
        f = fragments[j]
        if route[i:i+len(f)] != f:
            return None
        if i and _weight(route[i-1], route[i]) > max_join:
            return None
        order.append(j)
        i += len(f)
    return tuple(order)


def blocking_edges(order):
    """Exact directed tour arcs (including dummy ends) for a negative clause.

    The region solver's dummy node is len(order).  Negate the literal of
    every returned edge in one clause, not separate unit clauses.  If an
    edge has already been removed by sound pruning, this order is already
    impossible and its clause is unnecessary.
    """
    order = tuple(order)
    m = len(order)
    if m == 0 or set(order) != set(range(m)):
        raise ValueError("order must be a permutation of fragment indices")
    tour = (m,) + order + (m,)
    return tuple(zip(tour, tour[1:]))
