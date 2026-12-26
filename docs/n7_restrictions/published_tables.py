"""Compare the report's limits with the published capacity tables (issue #12).

Run from the repository root with Python 3.10+ and assertions enabled:
    python docs/n7_restrictions/published_tables.py
    python docs/n7_restrictions/published_tables.py --binary ./fixed_companion
"""
import argparse
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

if __package__:
    from .check import HERE, LETTERS, START, ceiling, jump, moves, row_from, supports, table
else:
    from check import HERE, LETTERS, START, ceiling, jump, moves, row_from, supports, table

TABLE = HERE / "published_capacity.csv"
ROWS = table(TABLE.name)
# CHAIN[s][h]: most rows with h holes and s joins of shift four. RING: closed.
CHAIN = [[int(r[f"fours_{s}"]) for r in ROWS] for s in range(12)]
RING = [int(r["ring"]) for r in ROWS]
EXACT_RING = 64  # the ring row is an exact maximum for 0..63 holes


def fewest(k, fours=0):
    """Fewest holes that the table allows for k rows."""
    return next(h for h, rows in enumerate(CHAIN[fours]) if rows >= k)


def block_ceilings():
    """Fewest holes by the report's 8m-43k ceiling, by all its ceilings, by the table."""
    result = {}
    for k in range(1, 96):
        cap = 5 * k
        for start, value in [(6, 25), (9, 29), (13, 33), (20, 36), (24, 40), (31, 43)]:
            if k >= start:
                cap = value
        plain = max(0, -((cap - 5 * k) // 8))
        excess = max(plain, -((ceiling(k) - 2 * k) // 3))
        result[k] = plain, excess, fewest(k)
    return result


def schedule(d):
    """Largest B by X that the table allows for a main path at 5904 - d."""
    out = []
    for x in range(8):
        good = [b for b in range(65 + d - 6 * x) if CHAIN[x][64 + d - 6 * x - b] >= 92 + 5 * d - x - b]
        out.append(max(good, default=-1))
    return out


def compare():
    blocks = block_ceilings()
    plain = Counter((t > p) - (t < p) for p, _, t in blocks.values())
    excess = Counter((t > e) - (t < e) for _, e, t in blocks.values())
    assert plain == {1: 47, 0: 48}
    assert excess == {1: 10, 0: 35, -1: 50}
    assert all(5 * k - 8 * fewest(k) <= 43 for k in range(1, 100))
    print("Ordinary blocks of 1 to 95 rows, table against 8m-43k ceilings: stronger 47, equal 48, weaker 0")
    print("  against all ceilings for positive excess: stronger 10, equal 35, weaker 50")

    assert schedule(0) == [30, 27, 24, 18, 16, 10, 4, -1]
    assert schedule(1) == [23, 20, 14, 9, 11, 7, 1, -1]
    found = defaultdict(set)
    for name in ("all_complete.csv", "boundary_cases.csv"):
        for r in table(name):
            found[int(r["length"]), int(r["X"])].add(int(r["B"]))
    for d in (0, 1):
        for x, top in enumerate(schedule(d)[:7]):
            beyond = [b for b in range(top + 1) if b not in found[5904 - d, x]]
            # The table is loose here: the frontier replay found no main path.
            assert beyond == ({4: [13, 14, 15, 16], 5: [7, 8, 9, 10], 6: [3, 4]}.get(x, []) if d == 0 else [])
    print("All-complete schedule: the table allows nothing that the queue and the boundary replay left out")

    beyond, at = Counter(), 0
    for p in table("mixed_profiles.csv"):
        r, x, G = int(p["r"]), int(p["x"]), int(p["G"])
        cap = CHAIN[x][6 * r - (G + 16 * r + 15 * x) // 3]
        beyond[p["status"]] += r > cap
        at += r == cap and p["status"] == "open"
    assert beyond == {"excluded": 11, "open": 0} and at == 9
    print("601 mixed profiles: 11 beyond the table, all excluded already. 9 open ones exactly at it")

    ordinary, fours = [], []
    for o in table("mixed_options.csv"):
        t, h = int(o["companion_rows"]), int(o["companion_holes"])
        (fours if int(o["companion_excess"]) else ordinary).append((t, h))
    assert all(t <= RING[h] for t, h in ordinary) and all(t <= CHAIN[0][h] for t, h in fours)
    full = Counter(p for p in ordinary if p[0] == RING[p[1]])
    assert (len(ordinary), sum(full.values()), len(full), len(set(ordinary))) == (662, 141, 14, 152)
    assert (len(fours), sum(t == CHAIN[0][h] for t, h in fours)) == (93, 3)
    print("662 ordinary companion options: none beyond the ring row, 141 exactly at it. Single four: 3 of 93")
    dense = [(RING[h], h) for h in range(EXACT_RING) if 2 * RING[h] - 3 * h > 2 and RING[h] > 1]
    assert {(16, 8), (27, 16), (33, 18)} <= set(dense)
    print("Rings above score 2 in the ring row:", " ".join(f"{t}/{h}" for t, h in dense))


def closed(word, codes):
    """Classes of a companion, after replaying it from START."""
    p, classes = START, set()
    for k, code in zip(map(int, word), codes.split(",")):
        row = row_from(p)[:k]
        classes.update(c for _, c in row)
        p = jump(row[-1][0], code)
    assert p == START and len(classes) == sum(map(int, word))
    return classes


# A 53-row companion with 38 holes. Only a few supports remain eligible.
LONG = ("66466466646636663666466646646664663666264666366636663",
        "321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321,321")


def seven_fit(companion, main):
    """Can seven complete supports form a forest with these two pieces? Plain search."""
    pool = [s for s in supports(5).values() if len(s & companion) <= 1 and len(s & main) <= 1]

    def go(trees, start, missing):
        if not missing:
            return True
        for i in range(start, len(pool) - missing + 1):
            hit = [t for t in trees if t & pool[i]]
            if all(len(t & pool[i]) == 1 for t in hit):
                rest = [t for t in trees if not t & pool[i]]
                if go(rest + [pool[i].union(*hit)], i + 1, missing - 1):
                    return True
        return False

    trees = [companion | main] if companion & main else [companion, main]
    return go(trees, 0, 7)


def short_mains(companion, rows, holes, starts):
    """Class sets of all ordinary runs from these marks, by plain enumeration."""
    found = set()

    def extend(p, r, h, seen):
        for k, (last, cls) in enumerate(row_from(p), 1):
            if cls in seen:
                return
            seen = seen | {cls}
            if h + 6 - k > holes:
                continue
            if r < rows:
                for _, q in moves(last, 3):
                    extend(q, r + 1, h + 6 - k, seen)
            elif h + 6 - k == holes and len(seen & companion) <= 1:
                found.add(seen)

    for p in starts:
        extend(p, 1, 0, frozenset())
    return found


def check_binary(executable):
    exe = str(Path(executable).resolve())
    def companions(t, h):
        out = subprocess.run([exe, str(TABLE), "rings", str(t), str(h)],
                             check=True, capture_output=True, text=True).stdout.split("\n")[:-1]
        for line in out:
            word, codes = line.split()
            assert (len(word), 6 * t - len(closed(word, codes))) == (t, h)
        return out
    # Sizes of complete lists, and nothing one row above the exact ring row.
    sizes = {(5, 0): 1, (10, 6): 2, (12, 8): 1, (13, 10): 1, (16, 8): 1, (21, 14): 12, (24, 16): 1, (28, 19): 2}
    for key, n in sizes.items():
        assert len(companions(*key)) == n, key
    for h in range(24):
        if RING[h] > 1:
            assert not companions(RING[h] + 1, h)
    # The main search against a plain enumeration, on short runs with six holes.
    companion = closed(*LONG)
    runs = short_mains(companion, 5, 6, LETTERS[::840])
    fit = {frozenset(s) for s in runs if seven_fit(companion, s)}
    classes = [p for p in LETTERS if p[0] == "1"]
    out = subprocess.run([exe, str(TABLE), "mains", "53", "38", "5", "0", "840", "--sets", "6"],
                         input=" ".join(LONG) + "\n", check=True, capture_output=True, text=True).stdout
    assert {frozenset(classes[int(c)] for c in line.split()) for line in out.splitlines()} == fit
    assert (len(runs), len(fit)) == (13, 2)
    print("Main search agrees with plain enumeration: 13 short runs, 2 leave room for seven pieces")
    print("Companion lists reproduced, none above the ring row up to 23 holes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, help="path to the compiled fixed_companion")
    args = parser.parse_args()
    compare()
    if args.binary:
        check_binary(args.binary)
