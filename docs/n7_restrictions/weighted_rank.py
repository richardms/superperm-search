"""Check the fixed-path certificates of weighted_rank.md using integer arithmetic."""

import re
from collections import Counter
from pathlib import Path

if __package__:
    from .check import CODES, START, jump, row_from, supports, table
else:
    from check import CODES, START, jump, row_from, supports, table


def walk(start, word, closed=False):
    """A digit gives the length of a row. A bracket replaces its outgoing 321 join."""
    assert sorted(start) == list(START)
    assert re.fullmatch(r"([1-6](?:\[[123]{3}\])?)+", word)
    p, seen = start, set()
    rows = re.findall(r"([1-6])(?:\[([123]{3})\])?", word)
    for length, code in rows:
        row = row_from(p)[:int(length)]
        for _, cls in row:
            assert cls not in seen
            seen.add(cls)
        assert not code or code in CODES[3]
        p = jump(row[-1][0], code or "321")
    if closed:
        assert p == start
    else:
        assert not rows[-1][1]
    return seen, len(rows)


def adjusted_max(pieces, components, weights, penalty):
    """Include all pieces, even those that already close cycles."""
    def score(piece):
        cycles = sum(max(0, len(piece & comp) - 1) for comp in components)
        return sum(weights.get(c, 0) for c in piece) - penalty * cycles

    return max(map(score, pieces))


def rank_bound(full, loops, components, weights, D, L, u, B, remaining=0):
    """Return the raw integer bound, which can be negative. Use max(0, result) for rank.

    The caller checks the final tree budget and weights only classes outside fixed pieces.

    remaining bounds the number of further marks on the main path.
    """
    assert all(isinstance(n, int) for n in (D, L, u, B, remaining))
    assert D > 0 and L >= 0
    assert all(isinstance(w, int) and 0 <= w <= D for w in weights.values())
    assert not any(weights.get(c, 0) for comp in components for c in comp)
    assert min(u, B, remaining) >= 0
    a = adjusted_max(full, components, weights, L) if u else 0
    b = adjusted_max(loops, components, weights, L) if B else 0
    debit = sum(sorted(weights.values(), reverse=True)[:remaining]) if remaining else 0
    numerator = sum(weights.values()) - debit - u * a - B * b
    return -(-numerator // (D + L))


def check_certificates():
    full, loops = supports(5), supports(6)
    universe = set.union(*full.values())
    assert (len(universe), len(full), len(loops)) == (720, 504, 840)
    assert all(len(s) == 30 for s in full.values()) and all(len(s) == 6 for s in loops.values())
    companion, t = walk(START, "6666466662", closed=True)
    options = {(int(o["r"]), int(o["pure_loops"])) for o in table("mixed_options.csv")
               if (o["x"], o["companion_rows"], o["companion_holes"], o["companion_excess"])
               == ("0", "10", "6", "0")}
    results = {}
    for line in Path(__file__).with_suffix(".txt").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        start, word, cap, penalty, expected, digits = line.split()
        assert (start, word) not in results
        main, r = walk(start, word)
        B = 97 - t - r
        assert (r, B) in options and len(main & companion) <= 1
        assert len(main) + len(companion) + 7 * 30 + 6 * B == 720 + 8 + B
        components = [main | companion] if main & companion else [main, companion]
        outside = sorted(universe - main - companion)
        D, L = int(cap), int(penalty)
        assert len(digits) == len(outside)
        weights = {c: int(d, 36) for c, d in zip(outside, digits)}
        bound = rank_bound(full.values(), loops.values(), components, weights, D, L, 7, B)
        assert bound == int(expected), (start, word, bound)
        results[start, word] = bound
    return results


if __name__ == "__main__":
    results = check_certificates()
    assert len(results) == 39
    print("Cycle-rank lower bound, number of readings")
    for bound, count in sorted(Counter(results.values()).items()):
        print(bound, count)
