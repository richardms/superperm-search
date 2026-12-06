"""Converting between a route through the overlap graph and the string it produces.

A route is a sequence of permutation indices. Its string starts with the first
permutation in full, then appends the last W[a, b] symbols of b for each step a -> b.
"""
from __future__ import annotations

import numpy as np

from .graph import overlap_graph
from .perms import all_perms, parse, perm_index_table, unparse, window_codes


def route_length(route, n: int = 7) -> int:
    """Length of the string a route produces: n + the sum of its edge weights."""
    route = np.asarray(route, dtype=np.int64)
    if len(route) == 0:
        return 0
    return n + int(overlap_graph(n)[route[:-1], route[1:]].sum(dtype=np.int64))


def route_to_string(route, n: int = 7) -> str:
    route = np.asarray(route, dtype=np.int64)
    if len(route) == 0:
        return ""
    perms = all_perms(n)
    steps = overlap_graph(n)[route[:-1], route[1:]]
    pieces = [perms[route[0]]]
    pieces += [perms[b, n - k:] for b, k in zip(route[1:], steps)]
    return unparse(np.concatenate(pieces))


def string_to_route(string: str, n: int = 7) -> np.ndarray:
    """The permutations a string passes through, in order, as an int32 index array.

    Every window that is a permutation is listed, so one that appears twice is
    listed twice. Use hamiltonian_route for a route visiting each exactly once.

    route_to_string(string_to_route(s)) gives s back whenever s has no slack. If s
    has slack (characters before the first or after the last permutation, a stretch
    of more than n characters holding no permutation, or a step that adds more
    characters than the overlap needs), the rebuilt string is shorter than s and
    still passes through the same permutations in the same order.
    """
    idx = perm_index_table(n)[window_codes(parse(string, n), n)]
    return idx[idx >= 0].astype(np.int32)


def hamiltonian_route(string: str, n: int = 7) -> np.ndarray:
    """The route of a string with repeat visits dropped: each permutation once, in order of first appearance.

    This is the tour form used for the travelling-salesman search. Edge weights obey
    the triangle inequality, so dropping repeats never makes the route's string longer.
    """
    route = string_to_route(string, n)
    _, first = np.unique(route, return_index=True)
    return route[np.sort(first)]
