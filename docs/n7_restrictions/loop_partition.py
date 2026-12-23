"""Replay the loop-only experiment of rank_pilot.md on the pinned routes.jsonl.gz."""

import gzip
import hashlib
import io
import json
import re
import sys
from collections import Counter
from pathlib import Path

if __package__:
    from . import rank_pilot as pilot
else:
    import rank_pilot as pilot

wr = pilot.wr

# Add these to the forced loops. Check the actual incidence rank on every input.
CHOICE = """
123465 123547 125674 125746 125764 236457 236475 123754 236745 162734
127564 237645 124536 125367 125376 124563 125637 124653 126573 125473
127346 126534 265437 126354 273645 132547 132654 162574 132754 137254
142536 142563 142653 146327 146372 146732 147632 162537 152346 154326
156234 156432 174632 162453 164253 165234 165432 172354 172534 172543
173254 127543
""".split()


def marks(record):
    """The dataset gives the entry permutation. The row functions expect its exit."""
    entry, word = record["entry"], record["route"]
    assert sorted(entry) == list(wr.START)
    assert re.fullmatch(r"([1-6](?:\[[1-4]{3,4}\])?)*[1-6]", word)
    rows = re.findall(r"([1-6])(?:\[([1-4]+)\])?", word)
    mark, main, excess = entry[-1] + entry[:-1], set(), 0
    for digit, join in rows:
        row = wr.row_from(mark)[:int(digit)]
        main.update(c for _, c in row)
        assert not join or join in wr.CODES[len(join)]
        excess += max(0, len(join) - 3)
        mark = wr.jump(row[-1][0], join or "321")
    assert len(main) == sum(int(d) for d, _ in rows) == record["cycles"]
    assert len(rows) == record["rows"] and len(main) + 5 * record["loops"] == 720
    assert len(main) - 5 * (len(rows) + excess) == record["score"]
    return frozenset(main)


def reduce_problem(outside, eligible):
    """Remove forced child sets. Retain their loop names for the upper witness."""
    choices = [(key, frozenset(loop - {parent})) for key, loop in eligible.items()
               for parent in (loop - outside or loop)]
    forced = []
    while outside:
        counts = Counter(c for _, children in choices for c in children)
        c = min(outside, key=lambda x: (counts[x], x))
        if counts[c] != 1:
            break
        key, children = next(pair for pair in choices if c in pair[1])
        forced.append(key)
        outside = outside - children
        choices = [(k, s) for k, s in choices if not s & children]
    return (frozenset(outside), frozenset(s for _, s in choices)), forced


def has_partition(outside, choices):
    """Exact cover only. A partition may still contain cycles."""
    # One bit per choice. Selecting a set removes all choices sharing any child.
    groups = sorted(tuple(sorted(s)) for s in choices)
    masks = dict.fromkeys(sorted(outside), 0)
    for i, group in enumerate(groups):
        for c in group:
            masks[c] |= 1 << i
    conflicts = []
    for group in groups:
        mask = 0
        for c in group:
            mask |= masks[c]
        conflicts.append(mask)

    def visit(todo, available):
        if not todo:
            return True
        options = min((masks[c] & available for c in todo), key=int.bit_count)
        while options:
            bit = options & -options
            i = bit.bit_length() - 1
            if visit(todo.difference(groups[i]), available & ~conflicts[i]):
                return True
            options ^= bit
        return False

    return visit(set(outside), (1 << len(groups)) - 1)


def replay(path):
    raw = Path(path).read_bytes()
    assert hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest() == "eedabf0bc16f0cf929d1fffa0239d50f78dccb2d"
    loops = wr.supports(6)
    universe = set.union(*loops.values())
    records, splits = [], set()
    with gzip.open(io.BytesIO(raw)) as stream:
        for line in stream:
            r = json.loads(line)
            if r["kind"] != "kernel" or r["n"] != 7:
                continue
            tag = r["source"][0]
            if (r["score"], tag) in {(15, "known"), (20, "passes_fast_test"), (20, "leaves5")}:
                main = marks(r)
                records.append((tag, main))
                if tag == "known":
                    splits.add((main, r["split"]))

    problems, near, live = {}, set(), set()
    for tag, main in records:
        if main not in problems:
            outside = universe - main
            eligible = {k: loops[k] for k in sorted(loops) if len(loops[k] & main) <= 1}
            problems[main] = reduce_problem(outside, eligible)
            if tag in ("known", "leaves5"):
                # Integer cover with at most B loops rules out any positive weighted bound.
                missing = outside.copy()
                for _ in range(len(outside) // 5):
                    if not missing:
                        break
                    missing -= max(eligible.values(), key=lambda s: len(s & missing))
                assert not missing
        if tag == "leaves5":
            near.add(problems[main][0])
        if tag == "known":
            live.add(problems[main][0])

    for split in ("train", "val_ends"):
        assert {problems[m][0] for m, t in splits if t == split} == live
    shared, = near
    assert tuple(map(len, shared)) == (260, 598)
    dead = {problems[m][0] for tag, m in records if tag != "known"}
    assert not dead & live
    for problem in dead:
        assert not has_partition(*problem)
    for main, (problem, forced) in problems.items():
        if problem == shared:
            keys = forced + CHOICE
            assert len(keys) == len(set(keys)) == (720 - len(main)) // 5
            assert pilot.incidence_rank([main] + [loops[k] for k in keys]) == 3

    for tag in ("known", "leaves5", "passes_fast_test"):
        rows = [m for t, m in records if t == tag]
        cores = [problems[m][0] for m in rows]
        print(tag, "records, mains, reduced problems, shared:", len(rows), len(set(rows)),
              len(set(cores)), cores.count(shared))
    print("Distinct problems with no partition:", len(dead))


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        sys.exit("Run with assertions on and the path to routes.jsonl.gz")
    replay(sys.argv[1])
