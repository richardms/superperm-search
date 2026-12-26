"""Independent six-chain check for #112. Run with python -m experiments.six_chain_bound."""
from collections import Counter, defaultdict
from itertools import permutations

WORDS = tuple(map("".join, permutations("1234567")))


def cycle(word):
    i = word.index("1")
    return word[i:] + word[:i]


def chain(start):
    """Return the rotation classes and the permutations used as exits."""
    entry = start
    exits = set()
    for length in (4, 6, 6, 6) * 4:
        for i in range(length):
            last = entry[-1] + entry[:-1]
            exits.add(last)
            w = 3 if i == length - 1 else 2
            entry = last[w:] + last[:w][::-1]
    support = frozenset(map(cycle, exits))
    if entry != start or len(support) != 88:
        raise ValueError("expected a closed walk on 88 classes")
    return support, exits


def packings():
    """Fix the first chain by renaming and enumerate all disjoint sets through it."""
    chains = {}
    for start in WORDS:
        support, exits = chain(start)
        if chains.setdefault(support, exits) != exits:
            raise ValueError("one support has different exits")
    if len(chains) != 1260:
        raise ValueError("unexpected placement count")

    def extend(chosen, candidates):
        if len(chosen) == 6:
            yield [(s, chains[s]) for s in chosen]
            return
        for i, s in enumerate(candidates):
            yield from extend(chosen + [s], [a for a in candidates[i + 1:] if a.isdisjoint(s)])

    first = next(iter(chains))
    yield from extend([first], [s for s in chains if s.isdisjoint(first)])


def rows(packing):
    """Labels identify a free class or a whole chain. A path may use each label once."""
    label = {c: c for c in map(cycle, WORDS)}
    forbidden = set()
    for i, (support, exits) in enumerate(packing):
        forbidden.update(exits)
        for c in support:
            label[c] = i
    for start in WORDS:
        entry = start
        used = set()
        for _ in range(6):
            last = entry[-1] + entry[:-1]
            c = label[cycle(last)]
            if c in used or last in forbidden:
                break
            used.add(c)
            yield start, last, frozenset(used)
            entry = last[2:] + last[:2][::-1]


def graph(labels, starts, ends):
    """All three-letter joins between rows with disjoint labels."""
    by_start = defaultdict(list)
    for i, start in enumerate(starts):
        by_start[start].append(i)
    edges = []
    for i, last in enumerate(ends):
        children = []
        for head in permutations(last[:3]):
            entry = last[3:] + "".join(head)
            children.extend(j for j in by_start[entry] if labels[i].isdisjoint(labels[j]))
        edges.append(children)
    return edges


def bound(edges, gain):
    """Relax disjointness to adjacent rows. Stop only at a fixed point."""
    best = gain.copy()
    # Every simple path uses at most 720 classes. Demand convergence even
    # though a finite horizon would suffice. A failure gives no certificate.
    for _ in range(720):
        new = [gain[i] + max(0, max((best[j] for j in js), default=0)) for i, js in enumerate(edges)]
        if new == best:
            return best
        best = new
    raise ValueError("no fixed point")


def check(packing):
    """Return the relaxed bound, count of stranded classes and exact hits of value >= 3."""
    starts, ends, labels = zip(*rows(packing))
    edges = graph(labels, starts, ends)
    gain = [len(row) - 5 for row in labels]
    best = bound(edges, gain)
    # A loop is a row of six. Every off-path free class must lie in one.
    covered = set().union(*(row for row in labels if len(row) == 6))
    stranded = set(map(cycle, WORDS)) - covered
    for support, _ in packing:
        stranded.difference_update(support)

    def visit(i, used, value, text):
        if value + best[i] < 3 or not used.isdisjoint(labels[i]):
            return
        used = used | labels[i]
        value += gain[i]
        text += str(len(labels[i]))
        if value >= 3:
            yield value, text, len(stranded - used)
        for j in edges[i]:
            yield from visit(j, used, value, text)

    # Visit every possible first row, retaining all qualifying prefixes.
    found = Counter(hit for i in range(len(labels)) for hit in visit(i, set(), 0, ""))
    return max(best), len(stranded), found


def summary():
    """Group the nine packings by bound, stranded classes and (value, rows, missed) counts."""
    totals = Counter()
    for packing in packings():
        upper, stranded, found = check(packing)
        totals[upper, stranded, tuple(sorted(found.items()))] += 1
    return totals


if __name__ == "__main__":
    for (upper, stranded, hits), count in sorted(summary().items()):
        print(f"{count} packing(s), bound {upper}, stranded {stranded}, hits {dict(hits)}")
