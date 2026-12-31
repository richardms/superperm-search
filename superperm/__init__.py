"""Foundations of the superpermutation search: evaluator, permutation tables, overlap graph, routes.

Permutations are indexed 0 .. n!-1 in lexicographic order, and strings use the
symbols "1" .. "n" (the tenth is "0"). The evaluator and the string side of the routes take n from
1 to 10. The overlap matrix needs (n!)**2 bytes, so it stops at n = 8. Functions default to n = 7.
"""
from .perms import all_perms, perm_index_table, perm_to_str, rank
from .evaluator import Evaluation, evaluate, is_superpermutation
from .graph import overlap_graph, overlap_graph_torch, route_lengths_torch
from .route import route_length, route_to_string, string_to_route, hamiltonian_route

__all__ = [
    "all_perms", "perm_index_table", "perm_to_str", "rank",
    "Evaluation", "evaluate", "is_superpermutation",
    "overlap_graph", "overlap_graph_torch", "route_lengths_torch",
    "route_length", "route_to_string", "string_to_route", "hamiltonian_route",
]
