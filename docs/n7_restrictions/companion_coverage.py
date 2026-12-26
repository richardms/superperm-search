"""Necessary main-path hits for a fixed n=7 companion (issues #14, #20).

Run from the repository root with Python 3.10+ and assertions enabled:
    python docs/n7_restrictions/companion_coverage.py
"""

import argparse
from collections import Counter, defaultdict
from functools import cache

if __package__:
    from .check import START, jump, moves, row_from, supports, table
else:
    from check import START, jump, moves, row_from, supports, table


def rotations(reading):
    return {reading[i:] + reading[:i] for i in range(len(reading))}


def support(word):
    """Replay from START, e.g. after rotating a four to the closing join."""
    p = START
    classes = set()
    for k, code in word:
        row = row_from(p)[:k]
        classes.update(c for _, c in row)
        p = jump(row[-1][0], code)
    assert p == START and len(classes) == sum(k for k, _ in word)
    return classes


def readings(rows, holes, fours=0):
    """One (row word with joins, companion classes) per cyclic reading.

    Cut after a maximum of rows * holes_so_far - holes * rows_so_far.
    Relabel the first mark to START. Tied cuts can give the same reading.
    """
    assert fours in (0, 1)
    found = {}

    def extend(p, i, used, left, seen, word):
        limit = (i + 1) * holes // rows
        for k, (last, cls) in enumerate(row_from(p), 1):
            if cls in seen:
                break
            seen = seen | {cls}
            count = used + 6 - k
            if count > limit or count + 5 * (rows - i - 1) < holes:
                continue
            for extra in range(min(left, 1) + 1):
                if left - extra > rows - i - 1:
                    continue
                for code, nxt in moves(last, 3 + extra):
                    if i + 1 < rows:
                        extend(nxt, i + 1, count, left - extra, seen, word + ((k, code),))
                    elif nxt == START:
                        reading = word + ((k, code),)
                        if fours:
                            # Use the report's names for the classes in this case.
                            cut = next(j for j, (_, c) in enumerate(reading, 1) if len(c) == 4)
                            reading = reading[cut:] + reading[:cut]
                        found.setdefault(min(rotations(reading)), reading)

    extend(START, 0, 0, fours, set(), ())
    return [(word, support(word)) for word in found.values()]


@cache
def catalogue():
    full, loops = supports(5), supports(6)
    return full, loops, set.union(*full.values())


def eligible(companion):
    full, loops, universe = catalogue()
    pieces = {key: s for key, s in full.items() if len(s & companion) <= 1}
    circles = {key: s for key, s in loops.items() if len(s & companion) <= 1}
    counts = Counter(c for s in pieces.values() for c in s)
    outside = universe - companion
    return pieces, circles, {c: counts[c] for c in outside}


def attach(components, support):
    """Disjoint sets of classes, represented by bit masks, one per tree."""
    joined = support
    rest = []
    for component in components:
        common = component & support
        if common.bit_count() > 1:
            return None
        if common:
            joined |= component
        else:
            rest.append(component)
    return (*rest, joined)


@cache
def class_bits():
    return {c: 1 << i for i, c in enumerate(sorted(catalogue()[2]))}


def mask(classes):
    bits = class_bits()
    return sum(bits[c] for c in classes)


def required_hits(companion, pieces, circles, targets, budget):
    """Fewest targets left to the main in the local forest relaxation."""
    if not targets:
        return 0

    def candidates(pool):
        options = [(len(s & targets), mask(s)) for s in pool.values() if s & targets]
        return sorted(options, reverse=True)

    full = candidates(pieces)
    loops = candidates(circles) if budget else []
    best = len(targets)

    def search(components, missing, pool, start, slots, then_loops):
        nonlocal best
        size = missing.bit_count()
        best = min(best, size)
        if not best:
            return

        # Sorted initial gains overestimate the saving from later choices,
        # even if the pieces overlap or are incompatible with the forest.
        extra = sum(g for g, _ in loops[:budget]) if then_loops else 0
        if slots:
            for i in range(start, len(pool)):
                saving = extra + sum(g for g, _ in pool[i:i + slots])
                if size - saving >= best:
                    return
                _, support = pool[i]
                if missing & support:
                    new = attach(components, support)
                    if new is not None:
                        search(new, missing & ~support, pool, i + 1, slots - 1, then_loops)

        # Stop taking complete pieces, even if some slots are unused.
        if then_loops and size - extra < best:
            search(components, missing, loops, 0, budget, False)

    search((mask(companion),), mask(targets), full, 0, 7, True)
    return best


def short_options():
    options = defaultdict(list)
    for row in table("mixed_options.csv"):
        t = int(row["companion_rows"])
        if t <= 16:
            key = t, int(row["companion_holes"]), int(row["companion_excess"])
            options[key].append(int(row["pure_loops"]))
    return options


def summary(key, budgets, details=False):
    """Minimise over readings at each budget. The target set varies by reading."""
    cases = readings(*key)
    assert cases and set(budgets) == set(range(max(budgets) + 1))
    counts = []
    minima = [720] * (max(budgets) + 1)
    for word, companion in cases:
        pieces, circles, degree = eligible(companion)
        counts.append((len(pieces), *(sum(d == k for d in degree.values()) for k in range(3))))
        targets = {c for c, d in degree.items() if d <= 2}
        hits = [required_hits(companion, pieces, circles, targets, b) for b in range(len(minima))]
        minima = list(map(min, minima, hits))
        if details:
            print(" ".join(f"{k}[{code}]" for k, code in word), "hits", hits)
            for c in sorted(targets):
                print(" ", c, sorted(name for name, s in pieces.items() if c in s))

    def span(values):
        a, b = min(values), max(values)
        return str(a) if a == b else f"{a}-{b}"

    fields = [*key, len(budgets), len(cases), *map(span, zip(*counts)), ", ".join(map(str, minima))]
    return "| " + " | ".join(map(str, fields)) + " |"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--show", nargs=3, type=int, metavar=("ROWS", "HOLES", "FOURS"),
                        help="print each cyclic representative and its target classes")
    args = parser.parse_args()
    options = short_options()
    if args.show:
        key = tuple(args.show)
        if key not in options:
            parser.error("no such short companion in mixed_options.csv")
        print(summary(key, options[key], details=True))
        return
    assert sum(map(len, options.values())) == 126
    for key, budgets in sorted(options.items()):
        print(summary(key, budgets), flush=True)


if __name__ == "__main__":
    main()
