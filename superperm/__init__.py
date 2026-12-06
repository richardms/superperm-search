"""Stage 1 foundations for the n = 7 superpermutation search.

Permutations are indexed 0 .. n!-1 in lexicographic order, and strings use the
symbols "1" .. "n". Everything is parametric in n so the small cases (n = 3, 4, 5),
whose minimal superpermutations are known, can be used as tests.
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
