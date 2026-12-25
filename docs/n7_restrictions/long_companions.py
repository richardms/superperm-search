"""Check how the long companions of long_companions.csv are settled (issue #12).

long_companions_searches.txt has one line per search: size, companion, parts, prefixes, complete
main paths and most eligible supports. If those are seven or more, a last number counts the main paths with
seven or more. long_companions_mains.txt has these main paths: size, companion, main rows and marks, start
mark and word. All others fail by the count of supports.

Run from the repository root with Python 3.10+, numpy and assertions enabled:
    python docs/n7_restrictions/long_companions.py                                 options, profiles and saved main paths
    python docs/n7_restrictions/long_companions.py --binary ./fixed_companion      and every companion, about two minutes
    python docs/n7_restrictions/long_companions.py --binary ./fixed_companion --jobs 37/27

The second form lists the companions of every size again and applies the nesting rule of
short_companions.md: a companion needs no search if a searched companion inside it, up to
relabelling, covers the same main path. --sizes limits this to some sizes. --jobs prints the companions of one
size that need a search. The searches themselves are not repeated here. long_companions.md gives
their command.
"""
import argparse
import subprocess
from collections import Counter, defaultdict
from itertools import permutations
from pathlib import Path

import numpy as np

if __package__:
    from . import short_companions as short
    from .check import HERE, table
else:
    import short_companions as short
    from check import HERE, table

# Searched with fixed_companion.cpp on 22 December 2026; see published_tables.md.
FIRST = {(30, 20), (31, 21), (31, 22), (32, 23)}
CLASSES = [(1,) + p for p in permutations(range(2, 8))]
NUMBER = {c: i for i, c in enumerate(CLASSES)}


def read_sizes():
    """{(t, h): row}, with the number columns as integers and `sources` as a list of sizes.

    `uses_short` says whether the companions of short_companions.csv count as sources too."""
    sizes = {}
    for row in table("long_companions.csv"):
        entry = {k: int(v) for k, v in row.items() if k != "sources"}
        entry["sources"] = [tuple(map(int, s.split("/"))) for s in row["sources"].split() if s != "short"]
        entry["uses_short"] = "short" in row["sources"].split()
        sizes[entry["t"], entry["h"]] = entry
    return sizes


def read_searches():
    """{(t, h): [(word, parts, prefixes, complete mains, most supports, mains with seven supports)]}, one entry
    per searched companion."""
    searches = defaultdict(list)
    for line in (HERE / "long_companions_searches.txt").read_text().splitlines():
        name, word, *numbers = line.split()
        t, h = map(int, name.split("/"))
        parts, prefixes, mains, most, *seven = map(int, numbers)
        assert len(seven) == (most >= 7), line
        searches[t, h].append((word, parts, prefixes, mains, most, *(seven or [0])))
    return searches


def read_mains():
    """{(t, h): [(companion, rows, marks, start mark, word)]}: every main path with seven or more eligible supports."""
    mains = defaultdict(list)
    for line in (HERE / "long_companions_mains.txt").read_text().splitlines():
        name, companion, target, start, word = line.split()
        mains[tuple(map(int, name.split("/")))].append((companion, *map(int, target.split(":")), tuple(map(int, start)), word))
    return mains


def ordinary_options():
    """{(t, h): main lengths} for the options with an ordinary main and an ordinary companion."""
    rows = defaultdict(set)
    for o in table("mixed_options.csv"):
        if o["x"] == o["companion_excess"] == "0":
            t, h, r = (int(o[k]) for k in ("companion_rows", "companion_holes", "r"))
            assert r not in rows[t, h]
            rows[t, h].add(r)
    return rows


def check_options(verbose=True):
    """Count the settled options and the profiles without an open one."""
    sizes, rows, searches, mains = read_sizes(), ordinary_options(), read_searches(), read_mains()
    assert set(searches) <= set(sizes) and set(mains) <= set(sizes)
    for (t, h), size in sizes.items():
        runs = searches[t, h]
        assert len({run[0] for run in runs}) == len(runs) == size["searches"], (t, h)
        assert (sum(run[2] for run in runs), sum(run[3] for run in runs), max((run[4] for run in runs), default=0)) \
            == (size["prefixes"], size["complete_mains"], size["most_supports"]), (t, h)
        assert t >= 17 and size["options"] == len(rows[t, h]), (t, h)
        assert set(range(size["shortest_main"], size["longest_main"] + 1)) == rows[t, h], (t, h)
        assert size["searches"] > 0 or not size["prefixes"]
        # check_mains tests the main paths with seven or more eligible supports one by one.
        saved = Counter(main[0] for main in mains[t, h])
        assert saved == {run[0]: run[5] for run in runs if run[5]}, (t, h, "a main path is missing")
        for source in size["sources"]:
            assert source in sizes and source[0] < t and source[0] - source[1] == t - h, (t, h, source)
    left, total = defaultdict(int), defaultdict(int)
    for (r, g), (options, settled) in short.check_profiles(verbose=False).items():
        total[r, g], left[r, g] = options, options - settled
    closed = 0
    for o in table("mixed_options.csv"):
        key = int(o["companion_rows"]), int(o["companion_holes"])
        if o["x"] == o["companion_excess"] == "0" and (key in sizes or key in FIRST):
            left[int(o["r"]), int(o["G"])] -= 1
            closed += 1
    assert min(left.values()) >= 0
    # Options with a four in the main path are in neither table of searches.
    other = sum(o["x"] != "0" for o in table("mixed_options.csv"))
    emptied = sorted(p for p, n in left.items() if not n)
    result = {"long": closed, "short": sum(total.values()) - sum(left.values()) - closed,
              "left": sum(left.values()) + other, "emptied": emptied}
    if verbose:
        print(f"{closed} options are settled beside companions of 17 rows or more, {result['short']} beside shorter ones; "
              f"{result['left']} of 755 are left")
        print(f"{len(emptied)} profiles (r, G) have no option left:", *emptied)
    return result


def check_mains(verbose=True):
    """No seven eligible supports beside a saved main path form a forest with it and the companion."""
    sizes, rows, searches, saved = read_sizes(), ordinary_options(), read_searches(), read_mains()
    largest = 0
    for (t, h), mains in saved.items():
        most = {run[0]: run[4] for run in searches[t, h]}
        found = defaultdict(int)
        assert len(set(mains)) == len(mains) <= sizes[t, h]["complete_mains"]
        for companion, r, m, start, word in mains:
            main_rows, joins = short.walk(word, start=start)
            main = frozenset(short.classes_of(main_rows))
            beside = frozenset(short.classes_of(short.walk(companion, closed=True)[0]))
            assert r in rows[t, h] and m == 518 - 5 * (97 - r - t) - (6 * t - h)
            assert len(main_rows) == r and sum(map(len, main_rows)) == len(main) == m and all(len(j) == 3 for j in joins)
            assert short.first_half_at_least_last([len(row) for row in main_rows])
            # Pure loops need no test: a lead needs a forest of seven supports first.
            eligible, forests, _ = short.end_test(main, beside, 0)
            assert eligible >= 7 and forests == 0, (companion, word)
            found[companion] = max(found[companion], eligible)
            largest = max(largest, short.largest_forest(main, beside))
        assert found == {companion: k for companion, k in most.items() if k >= 7}, (t, h)
    if verbose:
        print(f"{sum(map(len, saved.values()))} main paths have seven or more eligible supports; at most {largest} of them "
              f"form a forest with the main path and the companion")
    return largest


def images():
    """images()[c][s]: the class that relabelling s makes of class c, both as numbers."""
    relabellings = np.array(list(permutations(range(1, 8))), dtype=np.int64)
    weights = 7 ** np.arange(6, -1, -1)
    number = np.full(7 ** 7, -1, dtype=np.int16)
    number[(np.array(CLASSES) - 1) @ weights] = np.arange(720)
    out = np.empty((720, 5040), dtype=np.int16)
    turn, every = np.arange(7), np.arange(5040)[:, None]
    for c, letters in enumerate(CLASSES):
        moved = relabellings[:, np.array(letters) - 1]
        first = moved.argmin(axis=1)[:, None]                 # a class is written from the letter 1
        out[c] = number[(moved[every, (first + turn) % 7] - 1) @ weights]
    assert out.min() >= 0
    return out


class ClassSets:
    """Companions as sets of class numbers, compared up to relabelling."""

    def __init__(self):
        self.images = images()
        self.weights = np.random.default_rng(12).integers(1, 2 ** 62, 720, dtype=np.uint64)[self.images]
        self.to_first = np.array([np.flatnonzero(row == 0) for row in self.images])
        self.mirror = np.array([NUMBER[short.reversed_class(c)] for c in CLASSES])

    def key(self, classes):
        """Equal for two sets that are relabellings of each other. Others collide with negligible chance."""
        some = self.to_first[classes].ravel()                 # relabellings whose image contains class 0
        return int(self.weights[np.ix_(classes, some)].sum(axis=0, dtype=np.uint64).min())

    def one_inside(self, ordered, member):
        """Does a relabelling map a whole sequence of `ordered` to classes with member[class]?

        The sequences are sorted, so those with a common beginning follow each other and share its work."""
        alive, dead, shared = [np.arange(5040)], None, 0      # alive[d]: relabellings that fit the first d classes
        for sequence, common in ordered:
            shared = min(shared, common)
            if dead is not None and shared >= dead:           # starts with classes that already failed
                continue
            del alive[shared + 1:]
            dead = None
            for c in sequence[shared:]:
                alive.append(alive[-1][member[self.images[c, alive[-1]]]])
                if not len(alive[-1]):
                    dead = len(alive) - 1
                    break
            else:
                return True
            shared = len(sequence)
        return False


def ordered(sequences):
    """The sequences in order, each with the length of the beginning that it shares with the one before."""
    out, before = [], ()
    for sequence in sorted(map(tuple, sequences)):
        common = 0
        while common < min(len(before), len(sequence)) and before[common] == sequence[common]:
            common += 1
        out.append((sequence, common))
        before = sequence
    return out


def word_of(line):
    lengths, codes = line.split()
    return "".join(k + ("" if c == "321" else f"[{c}]") for k, c in zip(lengths, codes.split(",")))


def numbers_of(word):
    rows, _ = short.walk(word, closed=True)
    return [NUMBER[c] for c in short.classes_of(rows)]


class Companions:
    """One companion per class set for each size, and which of them need a search."""

    def __init__(self, executable):
        self.exe = str(Path(executable).resolve())
        self.sizes, self.rows, self.sets = read_sizes(), ordinary_options(), ClassSets()
        self.known, self.readings = {}, {}
        self.short = defaultdict(list)         # t - h -> [(classes, main rows without a lead)], from short_companions.csv
        found = defaultdict(set)
        for run in short.read_runs():
            if run["y"] == "0" and run["mains_with_forest"] == "0":
                found[run["word"], int(run["t"]) - int(run["h"])].add(int(run["main_rows"]))
        by_key = {}                            # the direction rule needs the mirror image searched as well
        for (word, d), rows in found.items():
            classes = numbers_of(word)
            by_key.setdefault((d, self.sets.key(classes)), [classes, set()])[1].update(rows)
        for (d, _), (classes, rows) in by_key.items():
            twin = by_key.get((d, self.sets.key(self.sets.mirror[classes])), (None, set()))[1]
            if rows & twin:
                self.short[d].append((classes, rows & twin))

    def of(self, t, h):
        """{key: (word, classes)} for one size."""
        if (t, h) not in self.known:
            out = subprocess.run([self.exe, str(HERE / "published_capacity.csv"), "rings", str(t), str(h)],
                                 check=True, capture_output=True, text=True).stdout.splitlines()
            found = {}
            for line in out:
                word = word_of(line)
                classes = numbers_of(word)
                assert len(set(classes)) == len(classes) == 6 * t - h
                found.setdefault(self.sets.key(classes), (word, classes))
            mirrors = {self.sets.key(self.sets.mirror[classes]) for _, classes in found.values()}
            assert mirrors == set(found), (t, h, "not closed under reversal, so the direction rule is not allowed")
            self.known[t, h], self.readings[t, h] = found, len(out)
        return self.known[t, h]

    def unsettled(self, t, h):
        """{key: word} for the companions that no searched companion inside them settles at every main length."""
        need, words = self.rows[t, h], {}
        inner = defaultdict(list)                  # main lengths that a companion settles -> such companions
        for source in self.sizes[t, h]["sources"]:
            inner[frozenset(self.rows[source] & need)] += [classes for _, classes in self.of(*source).values()]
        for classes, rows in self.short[t - h] if self.sizes[t, h]["uses_short"] else ():
            inner[frozenset(rows & need)].append(classes)
        inner = [(rows, ordered(sequences)) for rows, sequences in inner.items() if rows]
        for key, (word, classes) in self.of(t, h).items():
            member, left = np.zeros(720, dtype=bool), set(need)
            member[classes] = True
            for rows, sequences in inner:
                if left & rows and self.sets.one_inside(sequences, member):
                    left -= rows
            if left:
                words[key] = word
        return words


def check_companions(executable, only=None, verbose=True):
    """List every size again. Every companion that nesting leaves over must be among the searched ones."""
    companions, searches = Companions(executable), read_searches()
    for (t, h), size in companions.sizes.items():
        if only and (t, h) not in only:
            continue
        sets, words = companions.of(t, h), companions.unsettled(t, h)
        assert (companions.readings[t, h], len(sets)) == (size["readings"], size["class_sets"]), (t, h)
        assert len(words) == size["class_sets"] - size["nested"], (t, h, len(words))
        searched = {companions.sets.key(numbers_of(run[0])) for run in searches[t, h]}
        assert set(words) <= searched <= set(sets), (t, h, "a companion that needs a search was not searched")
        if verbose:
            print(f"{t} rows, {h} holes: {size['readings']} readings, {len(sets)} class sets, {size['nested']} settled "
                  f"by nesting, {size['searches']} searches for the other {len(words)}", flush=True)


def jobs(executable, t, h):
    """Lines "WORD TARGETS" for short_companions.c: every companion of this size that needs a search."""
    companions = Companions(executable)
    targets = ",".join(f"{r}:{518 - 5 * (97 - r - t) - (6 * t - h)}" for r in sorted(companions.rows[t, h]))
    return [f"{word} {targets}" for word in companions.unsettled(t, h).values()]


def size(text):
    t, h = map(int, text.split("/"))
    if (t, h) not in read_sizes():
        raise argparse.ArgumentTypeError(f"{text} is not in long_companions.csv")
    return t, h


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--binary", type=Path, help="path to the compiled fixed_companion")
    parser.add_argument("--sizes", nargs="+", type=size, metavar="T/H", help="check only these sizes")
    parser.add_argument("--jobs", type=size, metavar="T/H", help="print the searches of one size")
    args = parser.parse_args()
    if (args.jobs or args.sizes) and not args.binary:
        parser.error("--sizes and --jobs need --binary")
    if args.jobs:
        print(*jobs(args.binary, *args.jobs), sep="\n")
    else:
        check_options()
        check_mains()
        if args.binary:
            check_companions(args.binary, args.sizes)
