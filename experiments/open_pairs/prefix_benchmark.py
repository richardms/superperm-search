"""Reproduce the bounded #377 comparisons. No writes to search directories."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import random
import subprocess
from time import perf_counter

import prefix_price_pilot as p

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "open_pairs"


def separation():
    rec = json.loads((DATA / "prefix_separation.json").read_text())
    rows, joins = p.sc.walk(rec["word"])
    assert len(rows) == 44 and sum(map(len, rows)) == 238 and set(joins) <= set(p.CODES)
    with gzip.open(DATA / "m44_ordered.txt.gz", "rt") as src:
        assert "44:238 " + rec["word"] + "\n" in src
    prev = None
    for i in (42, 43, 44):
        a = frozenset(p.CID[x] for x in p.sc.classes_of(rows[:i]))
        assert len(a) == sum(map(len, rows[:i]))
        cat = p.catalogue(a)
        if i != 43:
            proof = rec[str(i)]
            c, s = proof["circles"], proof["supports"]
            assert len(c) == 97-i and len(s) == len(set(s)) == 7
            assert all(0 <= k < 840 for k in c) and all(0 <= k < 504 for k in s)
            supports = [p.SUPPORTS[k] for k in s]
            assert all(u in cat[0] for u in supports)
            assert a.union(*(p.CIRCLES[k] for k in c), *supports) == p.ALL
        if i == 42:
            assert all(rec["prices"][x] == 0 for x in a)
        q = [0 if x in a else w for x, w in enumerate(rec["prices"])]
        old, split = p.bounds(a, q, 44-i, 53, 0, cat)
        assert (sum(q), old, split) == {
            42: (36364, 5369, -3), 43: (35957, 5275, -3), 44: (35551, 252, -4)
        }[i]
        assert split < 0 and (prev is None or split <= prev)
        prev = split
        print(f"44:238 at depth {i}, total {sum(q)}, old slack {old}, split slack {split}")


def check_5905():
    """Derive the actual marked pieces of both first-corpus constructions."""
    path = ROOT / "data" / "corpus" / "first_corpus" / "strings_5905.txt"
    strings = [line.strip() for line in path.read_text().splitlines() if line.strip()]
    assert len(strings) == 2
    rng = random.Random(377)
    for word in strings:
        assert len(word) == 5905 and set(word) == set("1234567")
        order = list(dict.fromkeys(word[i:i+7] for i in range(len(word)-6)
                                   if len(set(word[i:i+7])) == 7))
        assert len(order) == 5040
        successor = {x: y[-1]+y[:-1] for x, y in zip(order, order[1:]+order[:1])}
        marks = {x for x in order if successor[x] != x}
        pieces = []
        while marks:
            start = successor[order[-1]] if not pieces else min(marks)
            x, piece = start, []
            while x in marks:
                marks.remove(x)
                piece.append(tuple(map(int, x)))
                x = successor[x]
            assert x == start
            pieces.append(piece)
        main, loops = pieces[0], pieces[1:]
        assert len(main) == 390 and len(loops) == 66
        for loop in loops:
            assert len(loop) == 6
            assert all(p.sc.rowstep(x) == y for x, y in zip(loop, loop[1:]+loop[:1]))
        classes = [frozenset(p.CID[p.sc.cls(x)] for x in piece) for piece in pieces]
        assert all(len(a) == len(piece) for a, piece in zip(classes, pieces))
        forest = []
        for piece in classes:
            forest = p.sc.attach(forest, piece)
            assert forest is not None
        assert forest == [p.ALL]
        # The full main is fixed, leaving only 66 loops. No Stage 8 budgets.
        a = classes[0]
        cat = p.catalogue(a)
        for q in ([int(i not in a) for i in range(720)],
                  [0 if i in a else rng.randrange(1000) for i in range(720)]):
            assert p.bounds(a, q, 0, 0, len(loops), cat, u=0)[1] >= 0
    print("both 5905 constructions passed in their 390-mark main / 66-loop scope")


def sample(mains):
    options = Path(__file__).with_name("options.txt").read_text().splitlines()
    for r, bs in ((36, 3), (37, 2), (41, 1), (44, 1)):
        if r == 36:
            with (gzip.open(mains, "rt") if mains.suffix == ".gz" else mains.open()) as src:
                lines = src.read().splitlines()
        else:
            with gzip.open(DATA / f"m{r}_ordered.txt.gz", "rt") as src:
                lines = src.read().splitlines()
        assert f"{lines[0].split()[0]} {(1 << bs) - 1} -" in options
        with gzip.open(DATA / "mains.tsv.gz", "rt") as src:
            digest = hashlib.sha256("".join(w+"\n" for w in sorted(lines)).encode()).hexdigest()
            assert any(line.split()[0] == lines[0].split()[0] and line.split()[-1] == digest
                       for line in src if line.strip())
        for line in sorted(lines, key=lambda x: hashlib.sha256(x.encode()).digest())[:16]:
            pair, word = line.split()
            rows, joins = p.sc.walk(word)
            assert len(rows) == r and pair == f"{r}:{sum(map(len, rows))}"
            assert set(joins) <= set(p.CODES)
            for d in (3, 0):
                a = frozenset(p.CID[c] for c in p.sc.classes_of(rows[:r-d]))
                assert len(a) == sum(map(len, rows[:r-d]))
                yield r, bs, d, a


def benchmark(mains, binary, lp):
    samples = list(sample(mains))
    data = "".join(" ".join(map(str, [97-r+d, *sorted(a)]))+"\n" for r, _, d, a in samples)
    start = perf_counter()
    lines = subprocess.run([str(binary.resolve())], input=data, check=True,
                           capture_output=True, text=True).stdout.splitlines()
    print(f"{len(lines)} cold starts in {perf_counter()-start:.3f}s")
    stats = Counter()
    start = perf_counter()
    for (r, bs, d, a), line in zip(samples, lines, strict=True):
        spare, *q = map(int, line.split())
        assert any(q)
        cat = p.catalogue(a)
        for b in range(bs):
            old, split = p.bounds(a, q, d, 97-r-b, b, cat)
            assert old == spare
            stats["evaluated"] += 1
            stats["tighter"] += split < old
            stats["old cut"] += old < 0
            stats["split cut"] += split < 0
    print(dict(stats), f"integer replay including catalogues in {perf_counter()-start:.3f}s")
    if lp:
        stats.clear()
        start = perf_counter()
        for r, bs, d, a in samples:
            if d:
                continue
            cat = p.catalogue(a)
            q = p.propose(a, (0, 97-r, 0), False, cat, normalise=True)
            assert q is not None
            for b in range(bs):
                counts = (0, 97-r-b, b)
                z = p.propose(a, counts, True, cat, normalise=True)
                assert z is not None
                old, same = p.bounds(a, q, *counts, cat)
                _, new = p.bounds(a, z, *counts, cat)
                stats["evaluated"] += 1
                stats["old cut"] += old < 0
                stats["split cut"] += min(same, new) < 0
        print(dict(stats), f"normalised LPs in {perf_counter()-start:.3f}s")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions for the pilot")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mains", type=Path)
    parser.add_argument("--weights", type=Path)
    parser.add_argument("--lp", action="store_true")
    args = parser.parse_args()
    if bool(args.mains) != bool(args.weights) or (args.lp and not args.weights):
        parser.error("supply --mains and --weights together for benchmarking")
    separation()
    check_5905()
    if args.mains:
        benchmark(args.mains, args.weights, args.lp)
