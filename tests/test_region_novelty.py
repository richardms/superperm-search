"""Independent exhaustive and stored-word regressions for #197."""
from collections import defaultdict
from itertools import permutations
from pathlib import Path

import pytest

from superperm.region_novelty import blocking_edges, fragment_order, spelling_routes


def render(route):
    # Independent overlap construction: maximize retained prefix of next word.
    out = route[0]
    for p in route[1:]:
        k = max(k for k in range(len(p)) if out.endswith(p[:k]))
        out += p[k:]
    return out


def first_order(word, n):
    return tuple(dict.fromkeys(word[i:i+n] for i in range(len(word)-n+1)
                               if len(set(word[i:i+n])) == n))


def cycle(p):
    return min(p[i:] + p[:i] for i in range(len(p)))


def pieces(route, free):
    result = []
    for p in route:
        if cycle(p) in free or not result or cycle(result[-1][-1]) in free:
            result.append([p])
        else:
            result[-1].append(p)
    return result


def test_all_three_symbol_spellings_exactly():
    # Exhaust the entire Hamiltonian route space, grouping by rendered word.
    by_word = defaultdict(set)
    for route in permutations(["".join(p) for p in permutations("123")]):
        by_word[render(route)].add(route)
    for word, expected in by_word.items():
        actual = list(spelling_routes(word, 3))
        assert len(actual) == len(set(actual))
        assert set(actual) == expected
    assert len(by_word) < 720  # some words have more than one spelling


def test_fragment_order_and_blocking_clause_against_every_node_order():
    nodes = [("123", "231"), ("312",), ("321", "213"), ("132",)]
    source = tuple(p for node in nodes for p in node)
    reachable = {}
    for order in permutations(range(len(nodes))):
        route = tuple(p for i in order for p in nodes[i])
        # Independent check of inter-node minimum overlap by constructing
        # the two boundary permutations as a word.
        if all(len(render((nodes[a][-1], nodes[b][0]))) - 3 <= 2
               for a, b in zip(order, order[1:])):
            reachable[route] = order
    for route in permutations(source):
        assert fragment_order(route, nodes, 2) == reachable.get(route)
    # A negative clause for one exact directed tour forbids only that tour.
    orders = list(reachable.values())
    assert len(orders) > 1
    for order in orders:
        clause = set(blocking_edges(order))
        assert [other for other in orders if clause <= set(blocking_edges(other))] == [order]


def test_join_cap_does_not_apply_to_fixed_internal_steps():
    nodes = [("123", "321"), ("213",)]
    assert fragment_order(("123", "321", "213"), nodes, 1) == (0, 1)


def test_stored_5905_has_other_spelling_with_cap_four():
    word = "".join((Path(__file__).resolve().parents[1] /
                    "data/known/5905/7-5905-060.txt").read_text().split())
    assert len(word) == 5905
    first = first_order(word, 7)
    routes = list(spelling_routes(word, 7))
    assert first in routes and len(routes) == 8
    assert all(len(r) == len(set(r)) == 5040 and render(r) == word for r in routes)
    # The later occurrence of 6542317 produces an alternative order.
    p = "6542317"
    alternate = next(r for r in routes if r.index(p) > first.index(p)
                     and sum(a != b for a, b in zip(first, r)) <= 7)
    broken = set(zip(first, first[1:])) - set(zip(alternate, alternate[1:]))
    # Free one cycle at each end of the broken steps (at most three here).
    free = {cycle(a) for a, _ in broken}
    assert free == {"1654237", "1765423"}
    nodes = pieces(first, free)
    a = fragment_order(first, nodes, 4)
    b = fragment_order(alternate, nodes, 4)
    assert a is not None and b is not None and a != b
    # Blocking first occurrence alone leaves this alternative legal tour.
    assert not set(blocking_edges(a)) <= set(blocking_edges(b))


def test_invalid_input():
    with pytest.raises(ValueError):
        list(spelling_routes("123", 3))
    with pytest.raises(ValueError):
        fragment_order(("123", "231"), [("123",), ("123",)], 4)
    with pytest.raises(ValueError):
        blocking_edges((0, 0))
