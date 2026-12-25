from collections import Counter

from experiments.interleaved_loops import CROSSINGS, one_walk, pairs, segments, stranded, witness
from superperm.kernel import make_kernel


def test_order_against_successors():
    for n, count, alternating in ((6, 23, 4), (7, 58, 12)):
        kernel = make_kernel(str(n - 1) * 2, n=n)
        cases = dict(pairs(kernel))
        assert len(cases) == count and sum(cases.values()) == alternating
        for pair, good in cases.items():
            assert one_walk(kernel, pair) == good
        if n == 6:
            assert cases[CROSSINGS]
            assert all(not one_walk(kernel, [q]) for q in CROSSINGS)


def test_six_symbol_word():
    word = witness()
    windows = {word[i:i + 6] for i in range(len(word) - 5)}
    assert len(word) == 875
    assert sum(len(set(w)) == 6 for w in windows) == 720


def test_ring_segments():
    counts = Counter()
    minima = {}
    for k in segments():
        counts[k.score] += 1
        minima[k.score] = min(minima.get(k.score, 720), len(stranded(k)))
    assert counts == {27: 55, 32: 40}
    assert minima == {27: 14, 32: 23}
