from itertools import permutations

import pytest

from superperm.common_fragments import common_fragments, first_route, render, search
from superperm.corpus import canonical


def test_exact_domain_of_common_fragments():
    a = ("123", "231", "312", "321", "213", "132")
    b = ("312", "321", "213", "123", "231", "132")
    pieces = common_fragments(a, b)
    shared = set(zip(a, a[1:])) & set(zip(b, b[1:]))
    assert len(pieces) == len(a) - len(shared)
    got = {tuple(p for i in o for p in pieces[i]) for o in permutations(range(len(pieces)))}
    expected = {r for r in permutations(a) if shared <= set(zip(r, r[1:]))}
    assert got == expected and a in got and b in got


def test_search_against_brute_force_and_holdout():
    a = ("123", "231", "312", "321", "213", "132")
    b = ("312", "321", "213", "123", "231", "132")
    pieces = common_fragments(a, b)
    for cap in (1, 2, 3, 4, 7):
        for target in (9, 10, 13):
            possible = set()
            for ordered in permutations(pieces):
                # Use direct pair rendering to test boundary weights independently.
                if any(len(render((f[-1], g[0]))) - 3 > cap
                       for f, g in zip(ordered, ordered[1:])):
                    continue
                word = render(tuple(p for f in ordered for p in f))
                if len(word) <= target:
                    possible.add(canonical(word))
            out = search(a, b, possible, target, cap, 5)
            assert out.status == "none"
            if possible:
                hidden = min(possible)
                out = search(a, b, possible - {hidden}, target, cap, 5)
                assert out.status == "novel" and canonical(out.word) == hidden
                assert set(first_route(out.word, 3)) == set(a)


def test_single_common_fragment_and_end_arcs():
    a = first_route("123121321", 3)
    assert common_fragments(a, a) == (a,)
    assert search(a, a, {canonical(render(a))}, 9, 1, 5).status == "none"
    assert search(a, a, set(), 9, 1, 5).status == "novel"


def test_timeout_never_negative():
    a = first_route("123121321", 3)
    assert search(a, a, set(), 9, 3, 1e-12).status == "time"


def test_validation():
    with pytest.raises(ValueError):
        common_fragments(("123",), ("231",))
    with pytest.raises(ValueError):
        first_route("123", 3)


def test_default_join_cap_on_small_instances():
    a = first_route("123121321", 3)
    assert search(a, a, set(), 9).status == "novel"
    assert search(a, a, {canonical(render(a))}, 9).status == "none"
    with pytest.raises(ValueError):
        search(a, a, set(), 9, max_join=0)
