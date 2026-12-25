"""Two disjoint loops meeting a simple kernel twice each (#117)."""
from collections import Counter
from itertools import combinations

from superperm import is_superpermutation, route_to_string
from superperm.kernel import build_route, make_kernel, successor_map, tables

UNIT = "664663666466646646664"
CROSSINGS = (4, 18)
HANGING = (59, 112, 57, 131, 47, 121, 62, 141, 14, 15, 128, 3, 55,
           133, 124, 75, 119, 123, 103, 126, 70, 60, 20, 122, 64, 110)


def pairs(kernel):
    """Yield each eligible pair and whether its four contacts alternate."""
    order = {c: i for i, c in enumerate(kernel.cycles)}
    candidates = []
    forbidden = set(kernel.forbidden)
    for q, row in enumerate(tables(kernel.n).tc_cycles):
        if q in forbidden:
            continue
        hits = sorted(order[c] for c in row if c in order)
        if len(hits) == 2:
            candidates.append((q, set(row), hits))
    for (a, left, (i, j)), (b, right, (k, l)) in combinations(candidates, 2):
        if left.isdisjoint(right):
            yield (a, b), (i < k < j < l or k < i < l < j)


def one_walk(kernel, pair):
    """Independently follow permutation successors through the enlarged core."""
    t = tables(kernel.n)
    nxt = successor_map(kernel, pair)
    expected = set(kernel.cycles)
    for q in pair:
        expected.update(t.tc_cycles[q])
    seen = set()
    p = kernel.start
    while p not in seen:
        seen.add(p)
        if p == kernel.end:
            return len(seen) == kernel.n * len(expected) and set(t.cyc[list(seen)]) == expected
        p = nxt[p]
    return False


def stranded(kernel):
    """Classes off the path that no ordinary hanging loop could bring."""
    t = tables(kernel.n)
    root = set(kernel.cycles)
    missing = set(range(t.n_cycles)) - root
    forbidden = set(kernel.forbidden)
    for q, row in enumerate(t.tc_cycles):
        if q not in forbidden and len(root.intersection(row)) <= 1:
            missing.difference_update(row)
    return missing


def witness():
    kernel = make_kernel("55", n=6)
    t = tables(6)
    root = set(kernel.cycles)
    for q in CROSSINGS:
        root.update(t.tc_cycles[q])
    # Check that the remaining loops can actually be hung in tree order.
    pending = set(HANGING)
    while pending:
        q = next((q for q in sorted(pending) if len(root.intersection(t.tc_cycles[q])) == 1), None)
        if q is None:
            raise ValueError("cannot attach remaining loops")
        root.update(t.tc_cycles[q])
        pending.remove(q)
    route = build_route(kernel, CROSSINGS + HANGING)
    if route is None:
        raise ValueError("incomplete walk")
    word = route_to_string(route, 6)
    if len(word) != 875 or not is_superpermutation(word, 6):
        raise ValueError("invalid witness")
    return word


def segments():
    """Distinct directed consecutive segments of one 84-row ring, at values 27 and 32."""
    ring = UNIT * 4
    for size in range(1, len(ring) + 1):
        for text in sorted({(ring * 2)[i:i + size] for i in range(len(UNIT))}):
            value = sum(int(d) - 5 for d in text)
            if value in (27, 32):
                kernel = make_kernel(text)
                if kernel is None or kernel.score != value:
                    raise ValueError(text)
                yield kernel


if __name__ == "__main__":
    print("Six-symbol witness length", len(witness()))
    for n in (6, 7):
        kernel = make_kernel(str(n - 1) * 2, n=n)
        cases = list(pairs(kernel))
        if any(one_walk(kernel, p) != good for p, good in cases):
            raise ValueError("order and walk disagree")
        print(n, "symbols, disjoint pairs", len(cases), "alternating", sum(g for _, g in cases))
    print("Counts by (value, stranded classes)", sorted(Counter(
        (k.score, len(stranded(k))) for k in segments()).items()))
