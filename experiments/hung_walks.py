"""Reproduce the independent walks of two hung 3-cycles in issue #112.

Run python -m experiments.hung_walks for the canonical strings, one per line.
Both main paths have value 12. Each whole 3-cycle costs one, giving
5908 - (12 - 2) / 5 = 5906. Only the two walks change within each example.
The 20-row example uses 110 loops with hop 5 barred. The 24-row example
uses 106 loops. Both loop sets were found by searching mirror pairs.
This example makes no claim about other placements or shorter lengths.
"""

from itertools import product

from superperm import evaluate, rank, route_to_string
from superperm.kernel import make_kernel, successor_map, tables

# Loop numbers in tables(7). Each pair of entries gives two ways to walk
# the same 30 rotation classes, closing the fifth row with a 321 join.
# In the first example each support touches the main path once. In the
# second, both supports are disjoint from it and attach through loops.
DIRECT = (
    5, 19, 22, 23, 29, 34, 65, 67, 71, 89, 117, 118, 119, 128, 133, 134, 136, 137,
    148, 177, 178, 179, 183, 194, 199, 207, 267, 270, 276, 277, 280, 281, 301, 309,
    315, 346, 388, 393, 394, 395, 399, 402, 403, 404, 405, 406, 408, 410, 414, 416,
    420, 422, 424, 426, 427, 430, 434, 437, 439, 441, 442, 443, 446, 448, 451, 475,
    624, 630, 632, 637, 638, 648, 652, 656, 661, 665, 666, 668, 670, 671, 676, 677,
    692, 693, 702, 703, 704, 708, 712, 713, 714, 715, 716, 717, 718, 719, 723, 725,
    726, 728, 733, 739, 740, 741, 742, 743, 770, 773, 817, 818,
)
FLOATING = (
    5, 19, 25, 28, 50, 51, 62, 67, 109, 118, 126, 127, 140, 159, 161, 183, 185, 202, 207, 208,
    212, 214, 215, 218, 254, 265, 266, 276, 280, 282, 283, 286, 288, 289, 290, 291, 292, 293,
    294, 295, 296, 297, 298, 299, 300, 301, 308, 309, 311, 314, 324, 325, 329, 360, 384, 447,
    461, 475, 503, 564, 566, 584, 585, 603, 605, 613, 617, 619, 627, 629, 631, 640, 643, 644,
    646, 649, 652, 655, 682, 690, 691, 692, 697, 703, 706, 708, 710, 714, 715, 716, 718, 719,
    726, 732, 734, 735, 736, 740, 755, 761, 767, 771, 791, 813, 824, 827,
)
CASES = (
    ("66664666466466646666", DIRECT, (("7215346", "7215364"), ("7352146", "7352164")), 1),
    ("666646646664466646646666", FLOATING, (("5132467", "5132476"), ("6145237", "6145273")), 0),
)


def witnesses(digits, loops, pairs, touches):
    t = tables(7)
    main = make_kernel(digits)
    base = successor_map(main, loops)
    choices = []
    for entries in pairs:
        a, b = [make_kernel("66666", start=rank(s)) for s in entries]
        if set(a.cycles) != set(b.cycles) or len(set(a.cycles) & set(main.cycles)) != touches:
            raise ValueError("unexpected support or intersection with main path")
        choices.append((a, b))
    if set(choices[0][0].cycles) & set(choices[1][0].cycles):
        raise ValueError("3-cycles overlap")

    for left, right in product(*choices):
        nxt = base.copy()
        for walk in (left, right):
            # Close the last row by the same three-letter join as the first four.
            if t.w3[walk.end] != walk.start:
                raise ValueError("open chain")
            for exits, step in ((walk.w2_exits, t.w2), (walk.w3_exits, t.w3), ([walk.end], t.w3)):
                if main.end in exits or (nxt[exits] != t.w1[exits]).any():
                    raise ValueError("two pieces need the same exit")
                nxt[exits] = step[exits]

        route = [main.start]
        while len(route) < t.n_perms:
            route.append(int(nxt[route[-1]]))
        if route[-1] != main.end or len(set(route)) != t.n_perms:
            raise ValueError("incomplete route")
        word = route_to_string(route)
        result = evaluate(word)
        if result.length != 5906 or not result.valid or result.repeats:
            raise ValueError(result.summary())
        yield word


def renamed(word):
    # Each end is a permutation, so first occurrence fixes all seven names.
    return word.translate(str.maketrans(word[:7], "1234567"))


def representatives(case):
    words = {renamed(w) for w in witnesses(*case)}
    reverse = {w: renamed(w[::-1]) for w in words}
    if len(words) != 4 or set(reverse.values()) != words or sum(w == r for w, r in reverse.items()) != 2:
        raise ValueError("expected two symmetric words and one reversal pair")
    return sorted(w for w, r in reverse.items() if w <= r)


if __name__ == "__main__":
    strings = [w for case in CASES for w in representatives(case)]
    if len(set(strings)) != 6:
        raise ValueError("duplicate across examples")
    print(*strings, sep="\n")
