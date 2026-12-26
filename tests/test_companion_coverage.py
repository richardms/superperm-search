"""Checks for the local bounds in docs/n7_restrictions/companion_coverage.md."""

from collections import Counter
from itertools import combinations, permutations

from docs.n7_restrictions import companion_coverage as coverage


def is_forest(pieces):
    """Independent check via |edges| = |vertices| - |components|."""
    unseen = list(pieces)
    components = 0
    while unseen:
        components += 1
        pending = [unseen.pop()]
        while pending:
            piece = pending.pop()
            for other in unseen.copy():
                if not piece.isdisjoint(other):
                    unseen.remove(other)
                    pending.append(other)
    vertices = len(pieces) + len(set.union(*pieces))
    return sum(map(len, pieces)) == vertices - components


def exhaustive_hits(companion, full, loops, targets, budget):
    """Try every subset hitting targets, without bit masks or pruning."""
    def choices(pool, limit):
        useful = [s for s in pool.values() if s & targets]
        for n in range(min(len(useful), limit) + 1):
            yield from combinations(useful, n)

    best = len(targets)
    loop_choices = list(choices(loops, budget))
    for parts in choices(full, 7):
        for circles in loop_choices:
            pieces = (companion,) + parts + circles
            if is_forest(pieces):
                best = min(best, len(targets.difference(*pieces)))
    return best


def test_shared_class_is_legal_but_a_longer_cycle_is_not():
    # Three pieces meeting at one class form a star.
    star = coverage.attach((0b0011,), 0b0101)
    assert coverage.attach(star, 0b1001) == (0b1111,)
    # A chain through four different classes cannot close back on itself.
    chain = coverage.attach((0b0011,), 0b0110)
    chain = coverage.attach(chain, 0b1100)
    assert coverage.attach(chain, 0b1001) is None


def test_six_holes_with_a_four():
    (word, companion), = coverage.readings(13, 6, 1)
    assert len(coverage.rotations(word)) == 13
    full, loops, degree = coverage.eligible(companion)
    targets = {c for c, d in degree.items() if d <= 2}
    assert len(full) == 250
    assert targets == {"1263745", "1526374", "1347526", "1374562", "1475263", "1745623"}
    for b in range(4):
        assert coverage.required_hits(companion, full, loops, targets, b) == 4 - b
        assert exhaustive_hits(companion, full, loops, targets, b) == 4 - b


def test_independent_set_hits_on_partial_rows():
    # The 26-class certificate for issue #22. Optimality is unnecessary.
    (_, companion), = coverage.readings(13, 6, 1)
    targets = set("""
        1254376 1263745 1264735 1274653 1327564 1347526 1367452
        1374562 1432657 1452736 1462375 1475263 1526374 1546732
        1562347 1572463 1625734 1634725 1635427 1645372 1675243
        1723654 1743562 1745623 1753426 1763245
    """.split())
    full, loops, outside = coverage.eligible(companion)
    assert len(targets) == 26 and targets <= outside.keys()
    for pool in (full, loops):
        assert all(len(s & targets) <= 1 for s in pool.values())

    circle = [c for _, c in coverage.row_from("3174562")]
    row = set(circle[:5])
    assert row & targets == {"1745623", "1374562", "1743562"}
    assert row & companion == {"1734562"}
    assert circle[5] in companion

    maxima = [0] * 6
    for start in permutations(coverage.START):
        shared = hits = 0
        for i, (_, c) in enumerate(coverage.row_from("".join(start))):
            shared += c in companion
            if shared > 1:
                break
            hits += c in targets
            maxima[i] = max(maxima[i], hits)
    assert maxima == [1, 2, 2, 3, 3, 1]


def test_two_suppliers_can_still_force_a_hit():
    (word, companion), = coverage.readings(12, 8)
    assert len(coverage.rotations(word)) == 3  # periodic, including tied cuts
    full, loops, degree = coverage.eligible(companion)
    targets = {c for c, d in degree.items() if d <= 2}
    assert len(targets) == 8 and min(degree.values()) == 2
    assert max(len(s & targets) for s in full.values()) == 1
    assert coverage.required_hits(companion, full, loops, targets, 0) == 1
    assert coverage.required_hits(companion, full, loops, targets, 1) == 0


def test_sixteen_rows_including_all_subsets_without_loops():
    cases = coverage.readings(16, 13)
    assert len(cases) == 4
    assert sum(len(coverage.rotations(word)) for word, _ in cases) == 64
    distinct = {frozenset(c) for _, c in cases}
    assert len(distinct) == 2
    for classes in distinct:
        companion = set(classes)
        full, loops, degree = coverage.eligible(companion)
        assert len(full) == 205
        assert Counter(d for d in degree.values() if d <= 2) == {0: 1, 1: 16, 2: 5}
        for limit, expected in [(1, 7), (2, 10)]:
            targets = {c for c, d in degree.items() if d <= limit}
            assert exhaustive_hits(companion, full, loops, targets, 0) == expected
            assert coverage.required_hits(companion, full, loops, targets, 0) == expected
        targets = {c for c, d in degree.items() if d <= 2}
        assert [coverage.required_hits(companion, full, loops, targets, b)
                for b in range(6)] == [10, 7, 4, 3, 1, 0]


def test_short_option_counts():
    options = coverage.short_options()
    assert len(options) == 21
    assert sum(map(len, options.values())) == 126
    assert sum(len(set(bs)) for bs in options.values()) == 119
    assert options[12, 8, 0].count(0) == 2
