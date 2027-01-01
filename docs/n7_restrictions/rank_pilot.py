"""Fixed-path experiment for issue #35. Run with Python 3.10+ from the repository root."""

from collections import Counter
from itertools import combinations
from pathlib import Path

if __package__:
    from . import exchange_check as ex, weighted_rank as wr
else:
    import exchange_check as ex
    import weighted_rank as wr


def incidence_rank(pieces):
    """Count edges minus vertices plus components, omitting isolated classes."""
    components = []
    edges = 0
    for piece in pieces:
        edges += len(piece)
        touched = [c for c in components if c & piece]
        components = [c for c in components if not c & piece] + [piece.union(*touched)]
    return edges - len(pieces) - sum(map(len, components)) + len(components)


def greedy(fixed, pools):
    """Return an actual choice. Order by added cycles, then most components touched."""
    components = []
    chosen = []

    def add(piece):
        touched = [c for c in components if c & piece]
        components[:] = [c for c in components if not c & piece] + [piece.union(*touched)]
        chosen.append(piece)

    def cost(piece):
        hits = [size for c in components if (size := len(c & piece))]
        return sum(hits) - len(hits), -len(hits)

    for piece in fixed:
        add(piece)
    for pool, count in pools:
        available = [pool[k] for k in sorted(pool)]
        for _ in range(count):
            piece = min(available, key=cost)
            available.remove(piece)
            add(piece)
    return chosen


def known_tree(loops):
    corpus = Path(__file__).resolve().parents[2] / "data/corpus/first_corpus/strings_5905.txt"
    word = corpus.read_text().split()[0]
    order = ex.Order(ex.order_from_string(word, 7))
    assert order.is_tree() and order.length == len(word) == 5905
    main = order.pieces[0]["marks"]
    costs = [ex.dist(a, b) for a, b in zip(main, main[1:])]
    r = 1 + sum(c >= 2 for c in costs)
    x = sum(max(0, c - 2) for c in costs)
    B = len(order.pieces) - 1
    assert all(len(pc["word"]) == 6 for pc in order.pieces[1:])
    assert len(main) + 5 * B == 720 and r + x + B == 141
    assert len(main) - 5 * (r + x) == 15
    pieces = [{ex.canon(p) for p in pc["marks"]} for pc in order.pieces]
    assert all(s in loops.values() for s in pieces[1:])
    assert incidence_rank(pieces) == 0
    return pieces


def loop_control(loops):
    pieces = known_tree(loops)
    B = len(pieces) - 1
    outside = set.union(*loops.values()) - pieces[0]
    lower = wr.rank_bound([], loops.values(), pieces[:1], dict.fromkeys(outside, 1), 1, 0, 0, B)
    upper = incidence_rank(greedy(pieces[:1], [(loops, B)]))
    assert lower <= 0 <= upper
    return lower, upper


def pilot():
    full, loops = wr.supports(5), wr.supports(6)
    companion, _ = wr.walk(wr.START, "6666466662", closed=True)
    unique = {}
    for (start, word), lower in wr.check_certificates().items():
        main, r = wr.walk(start, word)
        key = frozenset(main), 87 - r
        unique[key] = max(lower, unique.get(key, 0))

    results = []
    for (main, B), lower in unique.items():
        pieces = greedy([main, companion], [(full, 7), (loops, B)])
        upper = incidence_rank(pieces)
        assert lower <= upper
        results.append((B, lower, upper))
    return results


def comparisons(results, same_budget=False):
    counts = Counter()
    for (B, a, b), (C, c, d) in combinations(results, 2):
        if same_budget and B != C:
            continue
        delta = (a - c) * (b - d)
        counts["agree" if delta > 0 else "reverse" if delta < 0 else "tie"] += 1
    return counts


if __name__ == "__main__":
    print("Known 5905 tree (true minimum 0), raw lower and greedy upper:", loop_control(wr.supports(6)))
    results = pilot()
    print("Pure loops, certified lower, greedy upper:", sorted(results))
    print("All pairs:", comparisons(results))
    print("Same loop budget:", comparisons(results, same_budget=True))
