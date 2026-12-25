"""Checks for docs/n7_restrictions/short_companions.md (issues #14 and #22).

Run from the repository root with Python 3.10+ and assertions enabled:

    python docs/n7_restrictions/short_companions.py
    python docs/n7_restrictions/short_companions.py --search ./short --replay ./replay

The first form reads the saved results and re-tests every saved main path.  The second also runs the compiled
enumerator (short_companions.c) on small cases and compares it with replay.cpp and with the saved results.

    python docs/n7_restrictions/short_companions.py --packed-all

also tests every main path of the packed list (short_companions_mains_packed.txt.gz), not every 200th.

Everything here is written from the definitions in README.md with the standard library only.  It shares no
code with short_companions.c or check.py.  From companion_coverage.py it takes one thing: the list of
companions of each type, to confirm that the runs covered exactly that list.

    python docs/n7_restrictions/short_companions.py --reference

repeats four start marks with the slow search in this file (about three minutes).
"""

import argparse
import csv
import gzip
import hashlib
import itertools
import re
import subprocess
from collections import Counter, defaultdict
from functools import cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
START = (1, 2, 3, 4, 5, 6, 7)
THIRTEEN = "6646664666466[4231]"             # the forced 13-row companion of the report


# ---------------------------------------------------------------- definitions

def rowstep(p):
    """abcdefg -> acdefgb"""
    return (p[0],) + p[2:] + (p[1],)


def join(p, code):
    """Next mark after a join: drop the first w letters, append the dropped letters number c1..cw,
    then move the last letter to the front."""
    w = len(code)
    q = p[w:] + tuple(p[int(c) - 1] for c in code)
    return (q[-1],) + q[:-1]


def cls(p):
    """Rotation class, written from the letter 1."""
    i = p.index(1)
    return p[i:] + p[:i]


def parse(word):
    """'664[312]5' -> rows [6, 6, 4, 5], joins ['321', '321', '312', '321'] (the join leaving each row)."""
    tokens = re.findall(r"\d|\[\d+\]", word)
    assert "".join(tokens) == word, word
    rows, joins = [], []
    for tok in tokens:
        if tok.startswith("["):
            joins[-1] = tok[1:-1]
        else:
            rows.append(int(tok))
            joins.append("321")
    return rows, joins


def walk(word, start=START, closed=False):
    """Marks row by row.  For a closed piece the last join must lead back to the first mark."""
    rows, joins = parse(word)
    p, out = start, []
    for i, k in enumerate(rows):
        assert 1 <= k <= 6
        row = [p]
        for _ in range(k - 1):
            p = rowstep(p)
            row.append(p)
        out.append(row)
        if i + 1 < len(rows) or closed:
            code = joins[i]
            assert sorted(code) == list("1234"[:len(code)]) and code != "1234"[:len(code)], code
            p = join(p, code)
    if closed:
        assert p == start, "the piece does not close"
    return out, joins


def classes_of(rows):
    return [cls(m) for row in rows for m in row]


@cache
def supports():
    """The 504 complete supports: the 30 classes inducing one circular order on five fixed letters."""
    out = defaultdict(set)
    for rest in itertools.permutations(range(2, 8)):
        c = (1,) + rest
        for five in itertools.combinations(range(1, 8), 5):
            r = tuple(a for a in c if a in five)
            i = r.index(min(r))
            out[five, r[i:] + r[:i]].add(c)
    assert len(out) == 504 and all(len(v) == 30 for v in out.values())
    return [frozenset(v) for v in out.values()]


@cache
def circles():
    """The 840 insertion circles: the six classes of a mark and its row steps."""
    seen, out = set(), []
    for p in itertools.permutations(range(1, 8)):
        if p in seen:
            continue
        orbit = [p]
        for _ in range(5):
            orbit.append(rowstep(orbit[-1]))
        assert rowstep(orbit[-1]) == p
        seen.update(orbit)
        out.append(frozenset(cls(x) for x in orbit))
    assert len(out) == 840 and all(len(c) == 6 for c in out)
    return out


ALL_CLASSES = frozenset((1,) + rest for rest in itertools.permutations(range(2, 8)))


# ---------------------------------------------------------------- bounds used by the search

def ceiling(k):
    """The report's ceiling on 8n - 43k for a block of k ordinary rows with n marks."""
    return 5 * k if k < 6 else 25 if k < 9 else 29 if k < 13 else 33 if k < 20 else 36 if k < 24 else 40 if k < 31 else 43


def score_cap(k):
    """The report's ceiling on 3n - 16k when the total jump excess of the order is positive."""
    return 13 if 70 <= k <= 88 else 14 if 46 <= k <= 95 else 20


# Row 0 of Table D of jhalfar/superpermutations (commit 507371d, proofs/n7_5901/table/capD.txt), read as the
# least number of holes of an ordinary chain of k rows, for k = 1..96.  The runs beside a companion with a four
# do not use it.  The runs beside an ordinary companion have it as their only bound: the rows marked `chain`
# in short_companions.csv.
CHAIN_HOLES = (
    0, 0, 0, 0, 0, 2, 2, 2, 2, 4, 4, 4, 4, 6, 6, 6, 8, 8, 8, 8, 10, 10, 10, 10, 12, 12, 12, 14, 14, 14, 14, 16,
    16, 16, 18, 18, 19, 19, 20, 20, 21, 22, 22, 23, 24, 24, 25, 26, 26, 26, 27, 28, 29, 29, 30, 30, 31, 32, 32,
    33, 34, 34, 34, 35, 36, 36, 38, 38, 39, 40, 40, 41, 42, 42, 43, 44, 44, 45, 45, 46, 47, 47, 48, 49, 49, 51,
    52, 52, 53, 54, 54, 55, 56, 57, 58, 58)


def blocks_ok(lengths, positive_excess, chain=False):
    """Every block of consecutive rows respects the ceilings, the score caps if the total excess is positive,
    and the published chain row if asked."""
    prefix = [0]
    for k in lengths:
        prefix.append(prefix[-1] + k)
    for i in range(len(lengths)):
        for j in range(i + 1, len(lengths) + 1):
            k, n = j - i, prefix[j] - prefix[i]
            if 8 * n - 43 * k > ceiling(k):
                return False
            if positive_excess and 3 * n - 16 * k > score_cap(k):
                return False
            if chain and 6 * k - n < CHAIN_HOLES[k - 1]:
                return False
    return True


def touches_chain(lengths):
    """Does some block sit exactly on the chain row at a length where that row is tighter than the ceilings?"""
    prefix = [0]
    for k in lengths:
        prefix.append(prefix[-1] + k)
    for i in range(len(lengths)):
        for j in range(i + 1, len(lengths) + 1):
            k, n = j - i, prefix[j] - prefix[i]
            if 6 * k - n == CHAIN_HOLES[k - 1] and (ceiling(k) + 43 * k) // 8 > n:
                return True
    return False


def check_chain_row(verbose=True):
    """The published chain row is never looser than the report's ceilings."""
    equal = tighter = 0
    for k in range(1, 97):
        by_ceiling = min(6 * k, (ceiling(k) + 43 * k) // 8)
        by_chain = 6 * k - CHAIN_HOLES[k - 1]
        assert by_chain <= by_ceiling, k
        equal += by_chain == by_ceiling
        tighter += by_chain < by_ceiling
    assert max(2 * k - 3 * CHAIN_HOLES[k - 1] for k in range(1, 96)) == 24      # the report: at most 24 through 95 rows
    if verbose:
        print(f"published chain row against the block ceilings, 1 to 96 rows: equal at {equal} lengths, "
              f"tighter at {tighter}, never looser")
    return equal, tighter


def first_half_at_least_last(lengths):
    half = len(lengths) // 2
    return sum(lengths[:half]) >= sum(lengths[len(lengths) - half:])


# ---------------------------------------------------------------- reversal of companions

def reversed_class(c):
    """Reading an order backwards reverses the cyclic order of every rotation class."""
    return (c[0],) + c[:0:-1]


def relabelled_class(c, s):
    d = tuple(s[v - 1] for v in c)
    i = d.index(1)
    return d[i:] + d[:i]


def relabelled(class_set, s):
    return frozenset(relabelled_class(c, s) for c in class_set)


def relabellings_into(source, target):
    """Every relabelling that maps the class set `source` into the class set `target`."""
    if len(source) > len(target):
        return []
    first, out = min(source), []
    for image in target:                     # where the first class goes, and how it is rotated
        for shift in range(7):
            s = [0] * 7
            for i in range(7):
                s[first[i] - 1] = image[(i + shift) % 7]
            if all(relabelled_class(c, s) in target for c in source):
                out.append(tuple(s))
    return out


def relabellings_onto(source, target):
    """Every relabelling that maps the class set `source` onto the class set `target`."""
    return relabellings_into(source, target) if len(source) == len(target) else []


def reversal_maps(words):
    """For each companion word: the pairs (index, relabelling) such that the relabelled mirror image of its
    class set is the class set of words[index]."""
    sets = [frozenset(classes_of(walk(w, closed=True)[0])) for w in words]
    out = []
    for s in sets:
        mirror = frozenset(reversed_class(c) for c in s)
        out.append([(i, perm) for i, other in enumerate(sets) for perm in relabellings_onto(mirror, other)])
    return out


def reversal_partners(words):
    """For each companion word: the indices of the words whose class set is a relabelling of its reversed
    class set.  The direction rule may be used on a list where every word has a partner in the list."""
    return [sorted({i for i, _ in maps}) for maps in reversal_maps(words)]


def mirror_image(sequence, perm):
    """The classes of a main path read backwards and relabelled."""
    return tuple(relabelled_class(reversed_class(c), perm) for c in reversed(sequence))


# ---------------------------------------------------------------- the end test

def attach(components, piece):
    """Add a piece to a forest given by the class sets of its components.  None if a cycle closes."""
    touched, rest = [], []
    for comp in components:
        k = len(comp & piece)
        if k >= 2:
            return None
        (touched if k else rest).append(comp)
    return rest + [frozenset(piece).union(*touched)]


def forests(eligible, base, count):
    """Every set of `count` eligible supports that forms a forest with the base components."""
    def rec(k, first, comps, chosen):
        if k == count:
            yield list(chosen), comps
            return
        for a in range(first, len(eligible) - (count - k) + 1):
            new = attach(comps, eligible[a])
            if new is not None:
                chosen.append(eligible[a])
                yield from rec(k + 1, a + 1, new, chosen)
                chosen.pop()
    yield from rec(0, 0, base, [])


def cover_with_loops(missing, comps, loops, budget):
    """Can at most `budget` pure loops cover `missing` while the incidence graph stays a forest?"""
    if not missing:
        return True
    if budget == 0:
        return False
    c = min(missing)
    for loop in loops:
        if c in loop:
            new = attach(comps, loop)
            if new is not None and cover_with_loops(missing - loop, new, loops, budget - 1):
                return True
    return False


def end_test(main, companion, loops_allowed, limit=200_000):
    """Seven complete supports, each meeting the main at most once and the companion at most once, in a
    forest with the main and the companion, and at most `loops_allowed` pure loops covering every class
    that is still missing.  Returns (eligible supports, forests of seven found, lead or not)."""
    shared = len(main & companion)
    assert shared <= 1
    eligible = [s for s in supports() if len(s & main) <= 1 and len(s & companion) <= 1]
    if len(eligible) < 7:
        return len(eligible), 0, False
    base = [main | companion] if shared else [main, companion]
    outside = ALL_CLASSES - main - companion
    loops = [c for c in circles() if len(c & main) <= 1 and len(c & companion) <= 1]
    seen = 0
    for chosen, comps in forests(eligible, base, 7):
        seen += 1
        assert seen <= limit, "too many forests of seven supports: raise the limit"
        if cover_with_loops(outside - frozenset().union(*chosen), comps, loops, loops_allowed):
            return len(eligible), seen, True
    return len(eligible), seen, False


def largest_forest(main, companion):
    """The largest number of eligible complete supports that form a forest with the main and the companion."""
    eligible = [s for s in supports() if len(s & main) <= 1 and len(s & companion) <= 1]
    best = 0

    def rec(first, comps, k):
        nonlocal best
        best = max(best, k)
        if k + len(eligible) - first <= best:
            return
        for a in range(first, len(eligible)):
            new = attach(comps, eligible[a])
            if new is not None:
                rec(a + 1, new, k + 1)

    rec(0, [main | companion] if main & companion else [main, companion], 0)
    return best


def largest_compatible(main, companion):
    """The largest number of eligible complete supports of which no two share more than one class.  A forest
    asks that of every two of its supports, so this number is never below largest_forest."""
    eligible = [s for s in supports() if len(s & main) <= 1 and len(s & companion) <= 1]
    clash = [[len(a & b) > 1 for b in eligible] for a in eligible]
    best = 0

    def rec(first, chosen):
        nonlocal best
        best = max(best, len(chosen))
        if len(chosen) + len(eligible) - first <= best:
            return
        for a in range(first, len(eligible)):
            if not any(clash[a][c] for c in chosen):
                rec(a + 1, chosen + [a])

    rec(0, [])
    return best


@cache
def class_bits():
    """One bit for every class: fewest_cycles does its set arithmetic on whole numbers."""
    return {c: 1 << i for i, c in enumerate(sorted(ALL_CLASSES))}


@cache
def support_bits():
    """The 504 supports in those bits, in the order of supports()."""
    return [sum(class_bits()[c] for c in s) for s in supports()]


def fewest_cycles(main, companion, count=7, below=None, pool=None):
    """The fewest cycles that `count` complete supports close with the main and the companion.  A lead needs 0.

    Join every piece to the classes that it visits.  In a shortest order that graph is a tree.  A support
    that shares k classes with one component of the pieces already placed closes k - 1 cycles there, and the
    total does not depend on the order of placing.  Returns (cycles, supports): the exact minimum over all
    choices of `count` supports from the 504, eligible or not, and one choice that reaches it.  The search
    is a branch and bound, which may stop early because the price of a support never falls when other pieces
    are placed first.  With `below`, only choices that close fewer cycles are looked for, and (below, None)
    says that there is none.  `pool` replaces the 504 supports by a list of class sets."""
    table = class_bits()
    pieces = support_bits() if pool is None else [sum(table[c] for c in s) for s in pool]
    assert len(pieces) >= count
    best, best_choice, placed = 30 * count if below is None else below, None, []      # a support closes at most 29

    def price(piece, comps):
        return sum(max(0, (comp & piece).bit_count() - 1) for comp in comps)

    def place(piece, comps):
        merged, apart = piece, []
        for comp in comps:
            if comp & piece:
                merged |= comp
            else:
                apart.append(comp)
        return apart + [merged]

    def rec(comps, closed, candidates, need):
        nonlocal best, best_choice
        if need == 0:
            best, best_choice = closed, list(placed)
            return
        priced = sorted((price(pieces[i], comps), i) for i in candidates)
        for j in range(len(priced) - need + 1):
            if closed + sum(c for c, _ in priced[j:j + need]) >= best:
                break                              # the cheapest `need` from here on already close too many
            c, i = priced[j]
            others = closed + c + sum(c2 for c2, _ in priced[j + 1:j + need - 1])
            placed.append(i)
            rec(place(pieces[i], comps), closed + c, [i2 for c2, i2 in priced[j + 1:] if others + c2 < best], need - 1)
            placed.pop()

    whole = sum(table[c] for c in main | companion)
    main_bits = sum(table[c] for c in main)
    rec([whole] if main & companion else [main_bits, whole ^ main_bits], 0, range(len(pieces)), count)
    if best_choice is None:
        return best, None
    family = supports() if pool is None else pool
    return best, [family[i] for i in best_choice]


def checksum(lines):
    """An order-free checksum of a list of main paths: the sum modulo 2^256 of the SHA-256 values of the
    lines `rows:marks start word`, each ending in a newline, as 64 hexadecimal digits."""
    total = sum(int(hashlib.sha256((line + "\n").encode()).hexdigest(), 16) for line in lines)
    return "%064x" % (total % (1 << 256))


# ---------------------------------------------------------------- a slow reference search

def reference_search(word, targets, start, positive_excess=True, direction=True, chain=False):
    """Every complete main path from ONE start mark beside the companion `word`, by a plain depth-first
    search.  Same rules as short_companions.c, written again from the note: rows of one to six marks, five
    ordinary joins, no class twice, at most one class shared with the companion, the block bounds on every
    block of consecutive rows and on the rows still to come, and the direction rule.  The block bounds are
    the report's ceilings, with its score caps if `positive_excess`, and with the published chain row if `chain`.
    Returns (list of (rows, marks, row word), number of prefixes visited)."""
    marks = list(itertools.permutations(range(1, 8)))
    number = {m: i for i, m in enumerate(marks)}
    class_of = [cls(m) for m in marks]
    step = [number[rowstep(m)] for m in marks]
    codes = ["321", "312", "231", "213", "132"]
    jump = [[number[join(m, c)] for m in marks] for c in codes]
    companion = frozenset(classes_of(walk(word, closed=True)[0]))
    longest = max(r for r, _ in targets)

    def cap(k):
        b = min((ceiling(k) + 43 * k) // 8, 6 * k)
        if chain and k:
            b = min(b, 6 * k - CHAIN_HOLES[k - 1])
        return min(b, (score_cap(k) + 16 * k) // 3) if positive_excess else b
    caps = [cap(k) for k in range(longest + 1)]

    def alive(target, i, n, first):
        """Can this target still be reached after i rows with n marks?  `first` = marks of its first half."""
        r, m = target
        rem, need = r - i, m - n
        if rem < 0 or need < rem or need > caps[rem]:
            return False
        if direction:
            half, middle = r // 2, r % 2
            if i <= half and 2 * (n + caps[half - i]) + 6 * middle < m:
                return False                    # the first half can no longer hold its share
            if i == r - half and first + n < m:
                return False                    # the last half would hold more than the first
        return True

    found, visited = [], 0
    seen, lengths, joins_used, total = set(), [], [], [0]

    def extend(p, shared, live):
        nonlocal visited
        i = len(lengths)
        q, added = p, []
        for k in range(1, 7):
            c = class_of[q]
            if c in seen:
                break
            if c in companion:
                if shared:
                    break
                shared = True
            seen.add(c)
            added.append(c)
            n = total[-1] + k
            if any(n - total[j] > caps[i + 1 - j] for j in range(i + 1)):
                break                           # a block ending here is too full, and longer rows are fuller
            still = [t for t in live if alive(t, i + 1, n, total[t[0] // 2] if i + 1 > t[0] // 2 else n)]
            if still:
                visited += 1
                lengths.append(k)
                total.append(n)
                for t in still:
                    if (i + 1, n) == t:
                        text = "".join(str(a) + ("" if b == "321" else f"[{b}]")
                                       for a, b in zip(lengths, joins_used + ["321"]))
                        found.append((t[0], t[1], text))
                onward = [t for t in still if t[0] > i + 1]
                if onward:
                    for code, table in zip(codes, jump):
                        nxt = table[q]
                        if class_of[nxt] not in seen:
                            joins_used.append(code)
                            extend(nxt, shared, onward)
                            joins_used.pop()
                lengths.pop()
                total.pop()
            q = step[q]
        seen.difference_update(added)

    extend(number[tuple(start)], False, list(targets))
    return found, visited


# ---------------------------------------------------------------- saved results

def read_runs():
    with open(HERE / "short_companions.csv", newline="") as f:
        return list(csv.DictReader(f))


def read_mains():
    """run name -> list of (rows, marks, start mark, word)"""
    out = defaultdict(list)
    for line in (HERE / "short_companions_mains.txt").read_text().splitlines():
        run, target, start, word = line.split()
        r, m = map(int, target.split(":"))
        out[run].append((r, m, tuple(int(ch) for ch in start), word))
    return out


PACKED_MAINS = "short_companions_mains_packed.txt.gz"
PACKED_SHA256 = "aa2ac2e47e4d3d058da3730fa76937bf9b83a1400177cadaab9f817a1695f2b3"      # of the unpacked text
PACKED_STEP = 200         # check_saved tests every 200th packed main path of a row, unless asked for all


@cache
def read_packed():
    """run name -> list of (rows, marks, start mark, word): the saved main paths of the rows whose list of main
    paths with seven or more eligible supports is too long for the text file.  The lines are those of
    short_companions_mains.txt, in a gzip file, and the unpacked text is pinned by its SHA-256.  So a test of
    every line (check_saved(packed_all=True)) holds for the file as it is."""
    out = defaultdict(list)
    path = HERE / PACKED_MAINS
    if path.exists():
        text = gzip.decompress(path.read_bytes())
        assert hashlib.sha256(text).hexdigest() == PACKED_SHA256, "the packed main paths are not the pinned ones"
        for line in text.decode().splitlines():
            run, target, start, word = line.split()
            r, m = map(int, target.split(":"))
            out[run].append((r, m, tuple(int(ch) for ch in start), word))
    return out


def sequence_digest(sequence):
    return hashlib.blake2b(repr(tuple(sequence)).encode(), digest_size=12).digest()


@cache
def packed_by_start(run):
    out = defaultdict(list)
    for r, m, start, word in read_packed()[run]:
        out[start].append((r, m, word))
    return out


_packed_walked = {}


def packed_has(run, r, m, sequence):
    """Is this class sequence among the packed main paths of the run at the target?  The first class of a main
    path is the class of its start mark, so only the packed lines from the seven marks of that class are walked."""
    sequence = tuple(sequence)
    digest = sequence_digest(sequence)
    first = sequence[0]
    for shift in range(7):
        start = first[shift:] + first[:shift]
        key = run, r, m, start
        if key not in _packed_walked:
            bucket = defaultdict(list)
            for r2, m2, word in packed_by_start(run).get(start, ()):
                if (r2, m2) == (r, m):
                    bucket[sequence_digest(classes_of(walk(word, start=start)[0]))].append(word)
            _packed_walked[key] = bucket
        # Use the digest only as an index. Confirm the full sequence even on a collision.
        for word in _packed_walked[key].get(digest, ()):
            if tuple(classes_of(walk(word, start=start)[0])) == sequence:
                return True
    return False


@cache
def listed_readings(t, h, y):
    """The closed companions with t rows, h holes and y fours as companion_coverage.py enumerates them,
    in its order, written as row words.  This is the only use of another file's code here."""
    import importlib
    import sys
    sys.path.insert(0, str(HERE))
    try:
        module = importlib.import_module("companion_coverage")
    finally:
        sys.path.remove(str(HERE))
    return tuple("".join(str(k) + ("" if code == "321" else f"[{code}]") for k, code in word)
                 for word, _ in module.readings(t, h, y))


# Companion types of which only some readings are searched.  Their runs are in the table as searches in their
# own right, and as the smaller companion of the nesting rule; they settle no option of their own type.
PARTIAL_TYPES = {(15, 12, 0)}
NEAR_CYCLES = 10          # check_saved counts the saved main paths beside which seven supports close fewer cycles


def relabelled_mark(mark, s):
    return tuple(s[v - 1] for v in mark)


@cache
def uncovered_readings(t, h, y, searched):
    """What a set of searched readings (a frozenset of their numbers in the list) leaves of a companion type.

    A search sees only the classes of its companion.  So a reading of the list is covered when it is searched
    itself or occupies the classes of a searched reading up to relabelling.
    Returns ({reading covered that way: the searched reading}, (the readings left open))."""
    listed = listed_readings(t, h, y)
    sets = {i: frozenset(classes_of(walk(listed[i], closed=True)[0])) for i in sorted(searched)}
    covered, missing = {}, []
    for j, word in enumerate(listed):
        if j not in sets:
            classes = frozenset(classes_of(walk(word, closed=True)[0]))
            same = [i for i, other in sets.items() if relabellings_onto(classes, other)]
            if same:
                covered[j] = same[0]
            else:
                missing.append(j)
    return covered, tuple(missing)


def target_gaps(runs):
    """For every companion type and main target of the table: the listed readings that no run covers there.

    An option is one main target.  A reading that was searched only for main paths of another length says
    nothing about it, so the readings are counted at each target on its own.
    Returns {(t, h, y, main rows, main marks): (readings left open)}."""
    there = defaultdict(set)
    for row in runs:
        key = tuple(int(row[k]) for k in ("t", "h", "y", "main_rows", "main_marks"))
        # Check the word before a later target can overwrite it in the per-type list.
        reading = int(row["reading"])
        listed = listed_readings(*key[:3])
        assert 0 <= reading < len(listed) and row["word"] == listed[reading], (
            row["run"], key, reading, "word does not match the listed reading")
        assert reading not in there[key], (row["run"], "a second run of the same reading at one target")
        there[key].add(reading)
    return {key: uncovered_readings(*key[:3], frozenset(readings))[1] for key, readings in there.items()}


def check_saved(verbose=True, packed_all=False):
    """Re-walk and re-test every saved main path and compare the totals with short_companions.csv.

    The packed main paths (read_packed) are all counted.  Every PACKED_STEP-th of each row is tested like a
    saved main path, or every one with packed_all."""
    runs, mains, packed = read_runs(), read_mains(), read_packed()
    with open(HERE / "mixed_options.csv", newline="") as f:
        options = {(int(o["r"]), int(o["companion_rows"]), int(o["companion_holes"]), int(o["companion_excess"]),
                    int(o["pure_loops"])): o for o in csv.DictReader(f) if o["x"] == "0"}
    assert set(mains) <= {row["run"] for row in runs}, "a saved main path belongs to no run of the table"
    # Every reading of a companion type must be searched at every target of the table, not only at some.
    for (t, h, y, r, m), absent in target_gaps(runs).items():
        assert bool(absent) == ((t, h, y) in PARTIAL_TYPES), (t, h, y, r, m, absent,
                                                              "a companion of the list was not searched at this target")
    listed_targets = {(row["run"], int(row["main_rows"]), int(row["main_marks"])) for row in runs}
    assert all((run, r, m) in listed_targets for run, paths in list(mains.items()) + list(packed.items())
               for (r, m, _, _) in paths), "a saved main path at a target that its run does not list"
    packed_runs = {row["run"] for row in runs if row["saved_main_paths"] == "seven_eligible_packed"}
    assert set(packed) <= packed_runs and not packed_runs & set(mains), "a run is packed or in the text file, not both"
    by_type, mirrors = defaultdict(dict), {}
    for row in runs:
        by_type[row["t"], row["h"], row["y"]][int(row["reading"])] = row["word"]
    for (t, h, y), readings in by_type.items():
        listed = listed_readings(int(t), int(h), int(y))
        searched = sorted(readings)
        words = [readings[i] for i in searched]
        # A search sees only the classes of the companion.  So every reading of the list must be searched
        # itself or occupy the classes of a searched reading up to relabelling.
        covered, missing = uncovered_readings(int(t), int(h), int(y), frozenset(searched))
        missing = list(missing)
        assert bool(missing) == ((int(t), int(h), int(y)) in PARTIAL_TYPES), (t, h, y, missing, "a companion of the list was not searched")
        mirrors[t, h, y] = {i: [(searched[k], perm) for k, perm in maps]
                            for i, maps in zip(searched, reversal_maps(words))}
        partners = {i: sorted({j for j, _ in mirrors[t, h, y][i]}) for i in searched}
        assert all(partners.values()), (t, h, y, "a reversed companion is missing from the list")
        # Two searched readings with a common mirror image occupy the same classes up to relabelling.
        # Their runs must agree in every count.
        twins = [(i, j) for i in searched for j in searched if i < j and partners[i] == partners[j]]
        counts = defaultdict(dict)
        for row in runs:
            if (row["t"], row["h"], row["y"]) == (t, h, y):
                counts[int(row["reading"])][row["main_rows"], row["main_marks"]] = tuple(
                    row[k] for k in ("parts", "prefixes_in_run", "complete_mains", "max_eligible_supports",
                                     "mains_with_seven_eligible", "mains_with_forest", "leads"))
        for i, j in twins:
            assert counts[i] == counts[j], (t, h, y, i, j, "relabelled companions with different counts")
        if verbose:
            print(f"companions with {t} rows, {h} holes, {y} four(s): {len(listed)} reading(s)"
                  + (f", {len(searched)} searched and the others relabellings of them {covered}" if covered else "")
                  + f"; mirror images {[partners[i] for i in searched]}"
                  + (f"; the same classes up to relabelling, and the same counts: {twins}" if twins else "")
                  + (f"; NOT a complete type: readings {missing} are not searched" if missing else ""))
    leads = touching = shortened = 0
    # type -> (main paths with seven or more eligible supports, largest forest, how often, largest set of
    #          eligible supports beside one of them that share at most one class in pairs)
    near = {}
    cycles = defaultdict(Counter)     # type -> fewest cycles that seven supports close, if under NEAR_CYCLES -> how often
    six = defaultdict(Counter)        # type -> the same number without a threshold -> main paths with a largest forest of six
    paths = defaultdict(dict)         # (type, reading, target) -> class sequence -> does a saved reading tie?
    closure = defaultdict(set)        # the same sequences, and for a run by orbits also their relabelled images
    packed_total = packed_tested = 0
    packed_types = set()
    packed_closure = defaultdict(set)   # (type, reading, target) -> digests of the packed class sequences
    packed_mirrors = defaultdict(list)  # the same key -> digests of the mirror images that must be among them
    for row in runs:
        t, h, y = (int(row[k]) for k in ("t", "h", "y"))
        rows_k, _ = walk(row["word"], closed=True)
        companion = frozenset(classes_of(rows_k))
        fours = sum(len(j) == 4 for j in parse(row["word"])[1])
        assert (len(rows_k), 6 * len(rows_k) - len(companion), fours) == (t, h, y), row
        r, m, loops_allowed = int(row["main_rows"]), int(row["main_marks"]), int(row["pure_loops"])
        assert r + t + loops_allowed == 97 - y                                   # the mixed-family budget
        assert m + len(companion) + 6 * loops_allowed + 210 == 719 + 9 + loops_allowed    # edges of the tree
        # An open option, or a run that is only the smaller companion of the nesting rule: beside a companion
        # with these rows the report has no option at this main length, and check_profiles makes sure that
        # an option of a larger companion follows from the run.
        option = options.get((r, t, h, y, loops_allowed))
        assert option is None or 3 * m - 16 * r == int(option["G"]), row
        assert row["bounds"] in ("report", "chain")    # report: block ceilings and score caps; chain: published row
        assert row["bounds"] == "chain" or y == 1      # the score caps need positive total excess
        # A run by orbits searched only the first start mark of each orbit under the relabellings that map
        # the companion onto itself.  Its list holds one main path per orbit; the others are their images.
        assert row["start_marks"] in ("all", "orbits")
        onto_itself = [s for s in relabellings_onto(companion, companion) if s != START]
        assert row["start_marks"] == "all" or onto_itself, row["run"]
        orbit_maps = onto_itself if row["start_marks"] == "orbits" else []
        stats = dict(mains=0, seven_eligible=0, with_forest=0, leads=0, max_eligible=0)
        lines = []
        # A packed row has too many main paths with seven or more eligible supports for the text file.  All of
        # them are counted here.  Every PACKED_STEP-th is tested like a saved main path, or every one.
        in_pack = row["saved_main_paths"] == "seven_eligible_packed"
        saved = [x for x in (packed if in_pack else mains)[row["run"]] if x[:2] == (r, m)]
        if in_pack:
            assert not orbit_maps and row["mains_with_forest"] == row["leads"] == "0", row["run"]
            assert len(saved) == int(row["mains_with_seven_eligible"]), (row["run"], r, len(saved))
            assert len(saved) <= int(row["complete_mains"]), (row["run"], r, len(saved), row["complete_mains"])
            packed_total += len(saved)
            packed_types.add((t, h, y))
            if not packed_all:
                saved = saved[::PACKED_STEP]
            packed_tested += len(saved)
        for (r2, m2, start, word) in saved:
            lines.append(f"{r}:{m} {''.join(map(str, start))} {word}")
            rows_m, joins = walk(word, start=start)
            lengths = [len(x) for x in rows_m]
            main = classes_of(rows_m)
            assert len(lengths) == r and len(main) == m and len(set(main)) == m
            assert all(len(j) == 3 for j in joins)
            assert blocks_ok(lengths, row["bounds"] == "report", chain=True)     # the chain row holds for every real path
            touching += touches_chain(lengths)
            assert first_half_at_least_last(lengths)
            half = r // 2
            tied = sum(lengths[:half]) == sum(lengths[r - half:])
            key = (row["t"], row["h"], row["y"]), int(row["reading"]), (r, m)
            if in_pack:
                # Digests, because whole class sequences of so many main paths do not fit in memory.  The mirror
                # image of a main path of the sample is in the sample only by chance, so this needs all of them.
                if packed_all:
                    packed_closure[key].add(sequence_digest(main))
                    if tied:
                        for partner, perm in mirrors[key[0]][key[1]]:
                            packed_mirrors[key[0], partner, key[2]].append(sequence_digest(mirror_image(main, perm)))
            else:
                seen = paths[key]
                seen[tuple(main)] = seen.get(tuple(main), False) or tied
                closure[key].add(tuple(main))
            for s in orbit_maps:
                assert relabelled_mark(start, s) > start, (row["run"], start, "not the first start mark of its orbit")
                closure[key].add(tuple(relabelled_class(c, s) for c in main))
            eligible, nforest, lead = end_test(frozenset(main), companion, loops_allowed)
            if eligible >= 7:
                size = largest_forest(frozenset(main), companion)
                in_pairs = largest_compatible(frozenset(main), companion)
                assert in_pairs >= size
                if size == 6:
                    six[t, h, y][fewest_cycles(frozenset(main), companion)[0]] += 1
                count, closest, at_closest, most_in_pairs = near.get((t, h, y), (0, 0, 0, 0))
                near[t, h, y] = ((count + 1,) + ((size, 1) if size > closest else (closest, at_closest + (size == closest)))
                                 + (max(most_in_pairs, in_pairs),))
            fewest = fewest_cycles(frozenset(main), companion, below=NEAR_CYCLES)[0]
            assert (fewest == 0) == (nforest > 0), (row["run"], start, word)
            if fewest < NEAR_CYCLES:
                cycles[t, h, y][fewest] += 1
            stats["mains"] += 1
            stats["seven_eligible"] += eligible >= 7
            stats["with_forest"] += nforest > 0
            stats["leads"] += lead
            stats["max_eligible"] = max(stats["max_eligible"], eligible)
        if row["saved_main_paths"] == "all":
            assert stats["mains"] == int(row["complete_mains"]), (row, stats)
            assert checksum(lines) == row["main_paths_checksum"], row["run"]
            assert stats["max_eligible"] == int(row["max_eligible_supports"]), (row, stats)
        else:
            # The full list is too long for the repository.  Only the main paths with seven or more eligible
            # supports are saved: the others fail the end test by that count alone.
            assert row["saved_main_paths"] in ("seven_eligible", "seven_eligible_packed"), row
            assert len(row["main_paths_checksum"]) == 64
            assert stats["mains"] == stats["seven_eligible"] <= int(row["complete_mains"]), (row, stats)
            if in_pack and not packed_all:
                assert stats["max_eligible"] <= int(row["max_eligible_supports"]), (row, stats)
            else:
                assert max(stats["max_eligible"], min(6, int(row["max_eligible_supports"]))) == int(row["max_eligible_supports"])
            shortened += 1
        if in_pack and not packed_all:
            assert stats["seven_eligible"] == len(saved) <= int(row["mains_with_seven_eligible"]), (row, stats)
        else:
            assert stats["seven_eligible"] == int(row["mains_with_seven_eligible"]), (row, stats)
        assert stats["with_forest"] == int(row["mains_with_forest"]), (row, stats)
        assert stats["leads"] == int(row["leads"]), (row, stats)
        leads += stats["leads"]
    # The direction rule keeps a main path whose halves tie in both directions.  So the mirror image of every
    # tied path must have been found as well, from another start mark and usually in another part or run.
    tied_paths = 0
    for (kind, reading, target), seen in list(paths.items()):
        for sequence, tied in seen.items():
            if tied:
                tied_paths += 1
                for partner, perm in mirrors[kind][reading]:
                    assert mirror_image(sequence, perm) in closure.get((kind, partner, target), ()), (kind, reading, target)
    for key, needed in packed_mirrors.items():
        assert all(d in packed_closure.get(key, ()) for d in needed), (key, "the mirror image of a packed main path is missing")
    if verbose:
        print(f"{len(runs)} rows of short_companions.csv agree with {sum(map(len, mains.values()))} saved main paths; leads: {leads}")
        print(f"{sum(map(len, paths.values()))} different class sequences; {tied_paths} have tied halves, and the mirror image "
              f"of each is saved too")
        print(f"every saved main path respects the published chain row, and {touching} sit exactly on it somewhere "
              f"where it is tighter than the report's ceilings")
        if shortened:
            print(f"{shortened} rows keep only their main paths with seven or more eligible supports")
        if packed_total:
            print(f"{packed_total} of those main paths are in {PACKED_MAINS}; "
                  + (f"all were tested like the saved ones, and the mirror images of the "
                     f"{sum(map(len, packed_mirrors.values()))} with tied halves are among them" if packed_all else
                     f"{packed_tested} were tested like the saved ones, every {PACKED_STEP}th of each row "
                     f"(--packed-all tests all)"))
        for (t, h, y), (count, closest, at_closest, most_in_pairs) in sorted(near.items()):
            assert closest < 7
            which = "saved" if (t, h, y) not in packed_types else "packed" if packed_all else "tested packed"
            print(f"companions with {t} rows, {h} holes, {y} four(s): {count} {which} main paths have seven or more "
                  f"eligible supports; the largest forest of eligible supports beside one of them has {closest}, "
                  f"reached by {at_closest}; beside none of them do more than {most_in_pairs} eligible supports "
                  f"share at most one class in pairs")
            if closest == 6:
                assert sum(six[t, h, y].values()) == at_closest
                print(f"  beside those {at_closest} with six in a forest, the fewest cycles that seven of the 504 supports close, "
                      f"without a threshold: " + ", ".join(f"{k} beside {n}" for k, n in sorted(six[t, h, y].items())))
        for (t, h, y), counts in sorted(cycles.items()):
            print(f"companions with {t} rows, {h} holes, {y} four(s): beside {sum(counts.values())} saved main paths some "
                  f"seven of the 504 supports close fewer than {NEAR_CYCLES} cycles with the main and the companion: "
                  + ", ".join(f"{k} beside {n}" for k, n in sorted(counts.items())))
        if not cycles:
            print(f"beside no saved main path do seven of the 504 supports close fewer than {NEAR_CYCLES} cycles")
    return leads


# ---------------------------------------------------------------- independent sets (issue #22)

def one_search(entry, row):
    """The rows of a run are one search: one companion, one set of bounds and one choice of start marks.  The
    nesting tests take these from the run, so a row with another label would borrow them from its neighbour."""
    assert all(entry[k] == row[k] for k in ("word", "bounds", "start_marks")), (
        row["run"], row["main_rows"], "the rows of a run differ in companion, bounds or start marks")


def settled_by_nesting(partly=None):
    """Options that need no search of their own type: {(t, h, y, main rows, pure loops): {reading: run}}.

    A main path shares at most one class with its companion, so it is also a main path beside every smaller
    companion inside it, and its eligible supports and their forests carry over.  An option is settled at its
    target when every reading of its companion type contains, up to relabelling, the companion of a run that
    lists the target and found no main path with seven eligible supports in a forest.  The bounds of that run
    must hold beside the option's companion: the published chain row holds beside every companion, the
    report's score bounds only beside one with a four.  The direction rule drops one direction of a main
    path, so the run of that companion's mirror image must list the target without such a main path as well.
    An option of which only some readings contain such a companion stays open; if `partly` is a dict it
    receives those options, with the readings that are settled."""
    info = {}
    for row in read_runs():
        entry = info.setdefault(row["run"], dict(word=row["word"], bounds=row["bounds"], targets={},
                                                 start_marks=row["start_marks"],
                                                 type=(int(row["t"]), int(row["h"]), int(row["y"]))))
        one_search(entry, row)
        entry["targets"][int(row["main_rows"]), int(row["main_marks"])] = row["mains_with_forest"] == row["leads"] == "0"
    for entry in info.values():
        entry["classes"] = frozenset(classes_of(walk(entry["word"], closed=True)[0]))
    for entry in info.values():
        mirror = frozenset(reversed_class(c) for c in entry["classes"])
        entry["mirrors"] = [other for other in info.values() if other["bounds"] == entry["bounds"]
                            and relabellings_onto(mirror, other["classes"])]
    own = defaultdict(set)                       # targets with runs of the option's own, completely searched type
    for entry in info.values():
        if entry["type"] not in PARTIAL_TYPES:
            own[entry["type"]].update(entry["targets"])
    with open(HERE / "mixed_options.csv", newline="") as f:
        options = [o for o in csv.DictReader(f) if o["x"] == "0" and int(o["companion_rows"]) <= 16]
    readings, inside, out = {}, {}, {}
    for o in options:
        t, h, y, r, b = (int(o[k]) for k in ("companion_rows", "companion_holes", "companion_excess", "r", "pure_loops"))
        target = (r, 518 - 5 * b - (6 * t - h))
        if target in own[t, h, y]:
            continue
        sources = [name for name, entry in info.items()
                   if (entry["bounds"] == "chain" or y) and entry["targets"].get(target)
                   and any(other["targets"].get(target) for other in entry["mirrors"])]
        if not sources:
            continue
        if (t, h, y) not in readings:
            readings[t, h, y] = [frozenset(classes_of(walk(w, closed=True)[0])) for w in listed_readings(t, h, y)]
        via = {}
        for k, classes in enumerate(readings[t, h, y]):
            for name in sources:
                if (name, t, h, y, k) not in inside:
                    inside[name, t, h, y, k] = bool(relabellings_into(info[name]["classes"], classes))
                if inside[name, t, h, y, k]:
                    via[k] = name
                    break
        if len(via) == len(readings[t, h, y]):
            out[t, h, y, r, b] = via
        elif via and partly is not None:
            partly[t, h, y, r, b] = via
    return out


def check_profiles(verbose=True):
    """Which options of mixed_options.csv the runs settle, by profile (main rows, G).

    An option is a companion type with its number of pure loops.  The runs cover it when the table has rows for
    that type and those main rows beside every reading of the type, up to relabelling (target_gaps).
    For direct exclusions this ledger requires zero forests and zero leads on every reading.
    The runs of a partly searched type cover no option.  An option without runs of its own is also settled when
    every reading of its type contains a searched companion (settled_by_nesting).  A run at a main length
    where its own type has no option must be the searched companion of an option settled that way, whether
    its type is searched completely or in part.
    Returns {profile: (options, settled)} for the options with an ordinary main."""
    with open(HERE / "mixed_options.csv", newline="") as f:
        options = [o for o in csv.DictReader(f) if o["x"] == "0"]
    keys = {tuple(int(o[k]) for k in ("companion_rows", "companion_holes", "companion_excess", "r", "pure_loops"))
            for o in options}
    covered, sources_only = {}, set()
    runs = read_runs()
    gaps = target_gaps(runs)
    for row in runs:
        t, h, y, r, m, b = (int(row[k]) for k in ("t", "h", "y", "main_rows", "main_marks", "pure_loops"))
        assert r + t + b == 97 - y and m == 518 - 5 * b - (6 * t - h), row["run"]
        partial = (t, h, y) in PARTIAL_TYPES
        if not partial:
            assert not gaps[t, h, y, r, m], (t, h, y, r, m, gaps[t, h, y, r, m],
                                             "a companion of the list was not searched at this target")
        if (t, h, y, r, b) not in keys:
            sources_only.add((row["run"], r))
        elif not partial:
            if row["mains_with_forest"] != "0" or row["leads"] != "0":
                raise AssertionError((row["run"], r, b, "direct exclusion requires zero forests and zero leads"))
            covered[t, h, y, r, b] = 3 * m - 16 * r
    partly = {}
    nested = settled_by_nesting(partly)
    assert not set(nested) & set(covered)
    used = {(run, key[3]) for key, via in nested.items() for run in via.values()}
    assert sources_only <= used, (sorted(sources_only - used),
                                  "a run that is no option of mixed_options.csv and settles none by nesting")
    profiles, hit = defaultdict(lambda: [0, 0]), set()
    for o in options:
        key = tuple(int(o[k]) for k in ("companion_rows", "companion_holes", "companion_excess", "r", "pure_loops"))
        count = profiles[int(o["r"]), int(o["G"])]
        count[0] += 1
        if key in covered:
            assert covered[key] == int(o["G"]), key
            count[1] += 1
            hit.add(key)
        elif key in nested:
            count[1] += 1
    assert hit == set(covered), "a run that is no option of mixed_options.csv"
    touched = {k: tuple(v) for k, v in profiles.items() if v[1]}
    emptied = sorted(k for k, (n, c) in touched.items() if n == c)
    if verbose:
        print(f"{len(covered)} of the {len(options)} options with an ordinary main in mixed_options.csv are searched"
              + (f" and {len(nested)} more follow from a searched companion inside theirs" if nested else "")
              + f", in {len(touched)} profiles; every option is settled for {emptied}")
        for (t, h, y), group in itertools.groupby(sorted(nested), key=lambda k: k[:3]):
            group = list(group)
            print(f"  by nesting: companions with {t} rows, {h} holes, {y} four(s), main paths of "
                  f"{sorted(k[3] for k in group)} rows, from {sorted(set(nested[group[0]].values()))}")
        some = defaultdict(list)
        for (t, h, y, r, b), via in sorted(partly.items()):
            some[t, h, y, tuple(sorted(via))].append(r)
        for (t, h, y, readings), rows in some.items():
            print(f"  still open: companions with {t} rows, {h} holes, {y} four(s), main paths of {rows} rows: only readings "
                  f"{list(readings)} of {len(listed_readings(t, h, y))} are searched or contain a searched companion")
        print("options left in the other profiles touched: "
              + ", ".join(f"{k}: {n - c}" for k, (n, c) in sorted(touched.items(), reverse=True) if n > c))
    return {k: tuple(v) for k, v in profiles.items()}


def check_nested(verbose=True):
    """Runs whose companion contains the companion of another run.

    A main path shares at most one class with its companion K.  So it is also a main path, for the same rows
    and marks, beside every companion whose classes lie inside K, and a support that is eligible beside K is
    eligible beside the smaller companion.  Two runs with the same bounds, a common target and nested class
    sets (up to relabelling) must therefore agree: the main paths beside the larger companion are exactly
    the main paths beside the smaller one that share at most one class with the larger.  Where both lists
    are saved in full that is tested both ways.  Where a list is shortened, every saved main path of the
    larger companion must be saved beside the smaller one if that list would keep it, and the larger
    companion cannot have more main paths.  The same one-way test holds when the larger companion has a
    four and its run used the report's score bounds while the smaller is ordinary and used the chain row:
    check_saved has made sure that every saved main path respects the chain row, so the main paths beside
    the larger companion must all be in the list of the smaller.  A packed list of the smaller companion is
    looked up by start mark (packed_has).  Returns the nested pairs as (smaller run, larger run, common
    targets, main paths compared)."""
    runs, mains = read_runs(), read_mains()
    info, saved = {}, defaultdict(set)
    for row in runs:
        entry = info.setdefault(row["run"], dict(word=row["word"], bounds=row["bounds"], targets={},
                                                 start_marks=row["start_marks"], orbits=row["start_marks"] == "orbits"))
        one_search(entry, row)
        entry["targets"][int(row["main_rows"]), int(row["main_marks"])] = row
    for run, entry in info.items():
        entry["classes"] = frozenset(classes_of(walk(entry["word"], closed=True)[0]))
        # a run by orbits lists one main path per orbit: the others are its images
        onto_itself = relabellings_onto(entry["classes"], entry["classes"]) if entry["orbits"] else [START]
        for r, m, start, word in mains[run]:
            sequence = classes_of(walk(word, start=start)[0])
            for s in onto_itself:
                saved[run, r, m].add(tuple(relabelled_class(c, s) for c in sequence))
    pieces = supports()
    pairs = []
    for small, a in info.items():
        for large, b in info.items():
            common = sorted(set(a["targets"]) & set(b["targets"]))
            if (a["bounds"], b["bounds"]) not in (("chain", "chain"), ("report", "report"), ("chain", "report")):
                continue
            if len(a["classes"]) >= len(b["classes"]) or not common:
                continue
            compared = 0
            for s in relabellings_into(a["classes"], b["classes"]):
                inverse = [0] * 7
                for i, v in enumerate(s):
                    inverse[v - 1] = i + 1
                for r, m in common:
                    row_a, row_b = a["targets"][r, m], b["targets"][r, m]
                    full_a = int(row_a["complete_mains"]) * (len(relabellings_onto(a["classes"], a["classes"])) if a["orbits"] else 1)
                    full_b = int(row_b["complete_mains"]) * (len(relabellings_onto(b["classes"], b["classes"])) if b["orbits"] else 1)
                    assert full_b <= full_a, (small, large, r, m)
                    for sequence in saved[large, r, m]:
                        image = tuple(relabelled_class(c, inverse) for c in sequence)
                        assert len(a["classes"].intersection(image)) <= 1
                        kept = row_a["saved_main_paths"] == "all" or sum(
                            1 for piece in pieces
                            if len(piece.intersection(image)) <= 1 and len(piece & a["classes"]) <= 1) >= 7
                        if kept and row_a["saved_main_paths"] == "seven_eligible_packed":
                            assert packed_has(small, r, m, image), (small, large, r, m, "missing beside the smaller")
                        elif kept:
                            assert image in saved[small, r, m], (small, large, r, m, "missing beside the smaller")
                        compared += kept
                    if row_a["saved_main_paths"] == row_b["saved_main_paths"] == "all" and a["bounds"] == b["bounds"]:
                        fitting = {image for image in (tuple(relabelled_class(c, s) for c in sequence)
                                                       for sequence in saved[small, r, m])
                                   if len(b["classes"].intersection(image)) <= 1}
                        assert fitting == saved[large, r, m], (small, large, r, m, "the two lists disagree")
                pairs.append((small, large, len(common), compared))
                break                                       # one relabelling is enough for the comparison
    if verbose and pairs:
        inside = defaultdict(list)
        for small, large, _, _ in pairs:
            inside[small].append(large)
        print(f"{len(pairs)} pairs of runs have nested companions and a common target; the main paths beside the "
              f"larger companion are those beside the smaller one that fit, {sum(p[3] for p in pairs)} compared:")
        for small, larger in inside.items():
            print(f"  {small} inside {', '.join(larger)}")
    return pairs


def check_independent_sets(verbose=True):
    """Every set in short_companions_sets.txt lies outside its companion and has at most one member in
    every eligible complete support and every eligible pure loop."""
    n = 0
    for line in (HERE / "short_companions_sets.txt").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        word, size, status, members = line.split(maxsplit=3)
        assert status in ("optimal", "best-found")
        companion = frozenset(classes_of(walk(word, closed=True)[0]))
        chosen = frozenset(tuple(int(ch) for ch in name) for name in members.split())
        assert len(chosen) == int(size) and chosen <= ALL_CLASSES and not chosen & companion
        for piece in supports() + circles():
            if len(piece & companion) <= 1:
                assert len(piece & chosen) <= 1, (word, sorted(piece & chosen))
        n += 1
    if verbose:
        print(f"{n} independent sets are valid certificates")
    return n


# ---------------------------------------------------------------- the compiled enumerator

def run_search(exe, *args, env=None):
    import os
    full = dict(os.environ)
    full.update(env or {})
    out = subprocess.run([str(exe), *map(str, args)], capture_output=True, text=True, env=full, check=True).stdout
    mains = [dict(f.split("=") for f in line.split()[1:]) for line in out.splitlines() if line.startswith("MAIN")]
    summary = next(line for line in out.splitlines() if line.startswith("starts"))
    return mains, int(re.search(r"prefixes (\d+)", summary).group(1))


def check_search(exe, replay=None, verbose=True):
    """Small runs of the compiled enumerator."""
    # 1. No companion, start mark 1234567, block ceilings only: the main paths of two all-complete cases.
    #    They must equal the raw list of replay.cpp (expected 362 and 14 readings).
    mains, _ = run_search(exe, "-", "65:353,62:338", -1, 0, "-", 0)
    got = {65: sorted(m["word"] for m in mains if m["target"] == "65:353"),
           62: sorted(m["word"] for m in mains if m["target"] == "62:338")}
    assert (len(got[65]), len(got[62])) == (362, 14), (len(got[65]), len(got[62]))
    for word in got[65] + got[62]:
        rows_m, joins = walk(word)
        lengths = [len(x) for x in rows_m]
        assert len(set(classes_of(rows_m))) == sum(lengths) and blocks_ok(lengths, False)
    if replay:
        for loops, r in ((27, 65), (30, 62)):
            out = subprocess.run([str(replay), "5904", "0", str(loops), str(loops), "--raw", "--list"],
                                 capture_output=True, text=True, check=True).stdout
            listed = sorted(re.findall(r"^B=\d+ ([1-6\[\]]+)$", out, flags=re.M))
            assert listed == got[r], (loops, len(listed), len(got[r]))
        if verbose:
            print("no companion: 362 and 14 main paths, identical to replay.cpp --raw --list")
    elif verbose:
        print("no companion: 362 and 14 main paths (pass --replay to compare the lists with replay.cpp)")
    # 2. One start mark beside the 13-row companion, with and without the direction rule.
    word = THIRTEEN
    kept, visited = run_search(exe, word, "83:446,82:441", -1, 120, "-", 0, env={"FIXMAIN_U": "1", "FIXMAIN_HALF": "1"})
    every, _ = run_search(exe, word, "83:446,82:441", -1, 120, "-", 0, env={"FIXMAIN_U": "1"})
    key = lambda m: (m["target"], m["word"])
    expected = sorted(key(m) for m in every if first_half_at_least_last(parse(m["word"])[0]))
    assert sorted(map(key, kept)) == expected and expected
    assert all(m["start"] == "".join(map(str, REFERENCE_START)) for m in every)
    assert visited == REFERENCE_PREFIXES, visited
    if verbose:
        print(f"direction rule on one start mark: {len(every)} main paths without it, {len(kept)} with it, "
              f"as expected; {visited} prefixes, the count of the reference search")
    # 3. One start mark of the first run against the saved list: the same complete main paths, no more, no fewer.
    start = "".join(map(str, REPEAT_START))
    saved = {(f"{r}:{m}", w) for r, m, s, w in read_mains()["13_6_1_r0_a"] if s == REPEAT_START}
    again, visited = run_search(exe, word, "83:446,82:441", -1, REPEAT_INDEX, "-", 0,
                                env={"FIXMAIN_U": "1", "FIXMAIN_HALF": "1"})
    assert all(m["start"] == start for m in again)
    assert {key(m) for m in again} == saved and len(saved) == REPEAT_MAINS, (len(again), len(saved))
    if verbose:
        print(f"start mark {start} of the first run again: {visited} prefixes, {len(again)} complete main paths, "
              f"exactly the saved ones")
    # 4. The published chain row in place of the score caps.
    import tempfile
    marks = list(itertools.permutations(range(1, 8)))
    with tempfile.TemporaryDirectory() as folder:
        table = Path(folder) / "chain.txt"
        table.write_text(" ".join(map(str, (0,) + CHAIN_HOLES)) + "\n")
        half = {"FIXMAIN_HALF": "1"}
        # (a) an ordinary companion: the prefix counts of the reference search
        for mark, expected in ORDINARY_PREFIXES.items():
            found, visited = run_search(exe, ORDINARY, "%d:%d" % ORDINARY_TARGET, -1, marks.index(mark), table, 0, env=half)
            assert visited == expected and not found, (mark, visited)
        # (b) a companion with a four: every saved main path is within the chain row, so the run without the
        #     score caps must find it again (and may find more)
        rows = {row["run"]: row for row in read_runs()}
        by_start = defaultdict(set)
        for r, m, s, w in read_mains()[REFIND_RUN]:
            by_start[s].add((f"{r}:{m}", w))
        refound = 0
        for s in sorted(by_start, key=lambda s: (-len(by_start[s]), s))[:3]:
            found, _ = run_search(exe, rows[REFIND_RUN]["word"], "80:431", -1, marks.index(s), table, 0, env=half)
            assert by_start[s] <= {key(m) for m in found}, s
            refound += len(by_start[s])
        # (c) the ordinary runs: the first saved main path of up to ORDINARY_REPEATS runs.  Its start mark again
        #     must give exactly the saved paths.  The direction rule dropped the mirror image of a path whose
        #     halves do not tie.  Without the rule that image must be found beside the mirror image of the
        #     companion, from one of the seven marks of its first class.
        targets, readings, saved = defaultdict(list), defaultdict(dict), read_mains()
        for row in read_runs():
            if row["bounds"] == "chain":
                targets[row["run"]].append(f"{row['main_rows']}:{row['main_marks']}")
                readings[row["t"], row["h"], row["y"]][int(row["reading"])] = row["word"]
        repeated = mirrored = 0
        for run in [run for run in targets if saved[run]][:ORDINARY_REPEATS]:
            row = rows[run]
            r, m, s, w = saved[run][0]
            expected = {(f"{r2}:{m2}", w2) for r2, m2, s2, w2 in saved[run] if s2 == s}
            found, _ = run_search(exe, row["word"], ",".join(targets[run]), -1, marks.index(s), table, 0, env=half)
            assert {key(x) for x in found} == expected, run
            repeated += len(expected)
            lengths = parse(w)[0]
            if sum(lengths[:r // 2]) == sum(lengths[r - r // 2:]):
                continue                                  # a tied path: check_saved has looked for its mirror image
            listed = readings[row["t"], row["h"], row["y"]]
            searched = sorted(listed)
            maps = reversal_maps([listed[i] for i in searched])[searched.index(int(row["reading"]))]
            partner, perm = searched[maps[0][0]], maps[0][1]
            image = mirror_image(classes_of(walk(w, start=s)[0]), perm)
            first, hit = image[0], False
            for shift in range(7):
                mark = first[shift:] + first[:shift]
                found, _ = run_search(exe, listed[partner], ",".join(targets[run]), -1, marks.index(mark), table, 0)
                hit = any(tuple(classes_of(walk(x["word"], start=mark)[0])) == image for x in found)
                if hit:
                    break
            assert hit, (run, "the mirror image of a saved main path was not found")
            mirrored += 1
        # (d) a companion that a relabelling maps onto itself.  The image of a main path is then a main path
        #     from the image of its start mark, with the same rows and joins, and FIXMAIN_RELABEL searches only
        #     the first start mark of each orbit.
        cset = frozenset(classes_of(walk(ORBIT_WORD, closed=True)[0]))
        (s,) = [s for s in relabellings_onto(cset, cset) if s != START]
        image_mark = tuple(s[v - 1] for v in ORBIT_START)
        a, b = marks.index(ORBIT_START), marks.index(image_mark)
        assert a < b
        target = "%d:%d" % ORBIT_TARGET
        from_a, visited_a = run_search(exe, ORBIT_WORD, target, -1, a, table, 0, env=half)
        from_b, visited_b = run_search(exe, ORBIT_WORD, target, -1, b, table, 0, env=half)
        sequence = lambda x, mark: tuple(classes_of(walk(x["word"], start=mark)[0]))
        assert from_a and visited_a == visited_b
        assert (sorted(tuple(relabelled_class(c, s) for c in sequence(x, ORBIT_START)) for x in from_a)
                == sorted(sequence(x, image_mark) for x in from_b))
        rule = dict(half, FIXMAIN_RELABEL="".join(map(str, s)))
        kept, visited = run_search(exe, ORBIT_WORD, target, 5040, a, table, 0, env=rule)
        dropped, nothing = run_search(exe, ORBIT_WORD, target, 5040, b, table, 0, env=rule)
        assert sorted(map(key, kept)) == sorted(map(key, from_a)) and visited == visited_a
        assert not dropped and nothing == 0
        try:
            run_search(exe, ORBIT_WORD, target, 5040, a, table, 0, env=dict(half, FIXMAIN_RELABEL="2134567"))
            raise AssertionError("a relabelling that moves the companion was accepted")
        except subprocess.CalledProcessError:
            pass
    if verbose:
        print(f"chain row only: the prefix counts of the reference search beside the ordinary companion, and "
              f"{refound} saved main paths of run {REFIND_RUN} found again from three start marks")
        print(f"ordinary runs: {repeated} saved main paths found again from their start marks, no others; "
              f"the mirror images of {mirrored} of them found without the direction rule")
        print(f"one start mark per orbit: beside {ORBIT_WORD} the {len(from_a)} main paths from one start mark and "
              f"those from its image are images of each other, in {visited_a} prefixes each; with FIXMAIN_RELABEL "
              f"the first is searched and the second is skipped")


REPEAT_START, REPEAT_INDEX, REPEAT_MAINS = (1, 7, 5, 3, 4, 2, 6), 680, 75    # about a minute on one core
REFIND_RUN = "16_9_1_r5"
ORBIT_WORD, ORBIT_TARGET, ORBIT_START = "6666366663", (73, 394), (3, 7, 5, 2, 4, 1, 6)
ORDINARY_REPEATS = 3
REFERENCE_START = (1, 3, 2, 4, 5, 6, 7)      # mark number 120 in lexicographic order
REFERENCE_PREFIXES = 5_367_240               # visited from that mark by short_companions.c in the first run
# The same comparison for an ordinary companion, where the only block bound is the published chain row:
# reading 0 of the 15-row, 14-hole list, target 82:442, and the prefixes visited from three start marks
# (their numbers in lexicographic order are 120, 1000 and 4000).
ORDINARY = "66646664[312]6[312]2662[312]6[312]4"
ORDINARY_TARGET = (82, 442)
ORDINARY_PREFIXES = {(1, 3, 2, 4, 5, 6, 7): 689_877, (2, 4, 3, 6, 7, 1, 5): 1_616_119, (6, 4, 2, 5, 7, 1, 3): 1_270_715}


def check_reference(verbose=True):
    """The slow search in this file, from one start mark of the first run: same complete main paths as the
    saved list and the same number of prefixes as the compiled enumerator."""
    import sys
    sys.setrecursionlimit(10_000)
    found, visited = reference_search(THIRTEEN, [(83, 446), (82, 441)], REFERENCE_START)
    saved = sorted((r, m, w) for r, m, start, w in read_mains()["13_6_1_r0_a"] if start == REFERENCE_START)
    assert sorted(found) == saved and saved, (found, saved)
    assert visited == REFERENCE_PREFIXES, visited
    if verbose:
        print(f"reference search from {''.join(map(str, REFERENCE_START))}: {visited} prefixes, "
              f"{len(found)} complete main path(s), as saved")
    for start, expected in ORDINARY_PREFIXES.items():
        found, visited = reference_search(ORDINARY, [ORDINARY_TARGET], start, positive_excess=False, chain=True)
        assert visited == expected and not found, (start, visited, found)
    if verbose:
        print(f"reference search beside the ordinary 15-row companion, chain row only: "
              f"{sorted(ORDINARY_PREFIXES.values())} prefixes from three start marks, no complete main path")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--search", help="compiled short_companions.c")
    parser.add_argument("--replay", help="compiled replay.cpp, to compare two raw lists")
    parser.add_argument("--reference", action="store_true",
                        help="repeat four start marks with the slow search in this file (minutes)")
    parser.add_argument("--packed-all", action="store_true",
                        help="test every main path of the packed list, not every 200th (much slower)")
    parser.add_argument("--write-chain", type=Path, metavar="FILE",
                        help="write the published chain row as a table file for short_companions.c and stop")
    args = parser.parse_args()
    if args.write_chain:
        args.write_chain.write_text(" ".join(map(str, (0,) + CHAIN_HOLES)) + "\n")
        return
    assert check_saved(packed_all=args.packed_all) == 0
    check_profiles()
    check_nested()
    check_chain_row()
    check_independent_sets()
    if args.reference:
        check_reference()
    if args.search:
        check_search(args.search, args.replay)
    print("all checks passed")


if __name__ == "__main__":
    main()
