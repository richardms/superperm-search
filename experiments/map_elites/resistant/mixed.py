"""One forced starter versus a broad control, plus a fresh-pool comparison."""

import gzip
import json
import random
from graphs import graph_key
from replay import canonical
from resistant import plan
from run_arms import digest

METHODS = ("broad", "mixed", "recent")
ROUNDS = 20


def make_inputs(stop):
    base = plan.make_inputs(stop)
    if not base:
        return
    past, hard, reference = base
    evidence = plan.ROOT / "evidence"
    prev = evidence / "resistant.jsonl.gz"
    assert digest(prev) == "fd5c67a1763a61cd1793b9bff3b85c43d83c0e1c178122d59a4e8bbf4c2c1478"
    broad = {graph_key(s): s for s in hard}
    for s in sorted(past[0]):
        broad.setdefault(graph_key(s), s)
    assert len(broad) == 372
    starts = json.loads(gzip.decompress((evidence / "starts.json.gz").read_bytes()))
    old = set(broad)
    old.update(graph_key(canonical(s)) for s in starts["long"])
    old.update(
        graph_key(canonical(line.split()[1]))
        for line in (plan.ROOT / "seeds.txt").read_text().splitlines()
    )
    assert len(old) == 926
    recent = {}

    def add(row):
        for _, s, *_ in row["hits"]:
            route = canonical(s)
            g = graph_key(route)
            if g not in old:
                recent[g] = min(route, recent.get(g, route))

    for row in starts["trials"]:
        add(row)
    assert len(recent) == 210 and old.union(recent) == reference
    with gzip.open(prev, "rt") as f:
        for line in f:
            if stop():
                return
            add(json.loads(line))
    assert len(recent) == 217 and not recent.keys() & broad.keys()
    reference.update(recent)
    assert len(reference) == 1143
    return past, list(broad.values()) + sorted(recent.values()), reference


def schedule(pool):
    assert len(pool) == 589
    seed = 730000000
    for wave in range(ROUNDS):
        seen = set()
        while len(seen) < 19:
            seed += 1
            rng = random.Random(seed)
            control = rng.sample(range(372), 12)
            # Keep the exact order of the other eleven. Swapping must change the
            # first route, and no route can occur twice in the same trial.
            anchor = rng.choice([i for i in range(19) if i not in control])
            if anchor in seen:
                continue
            seen.add(anchor)
            recent = random.Random(seed + 100000000).sample(range(372, 589), 12)
            indices = dict(broad=control, mixed=[anchor, *control[1:]], recent=recent)
            offset = (19 * wave + len(seen) - 1) % 3
            for j in range(3):
                method = METHODS[(offset + j) % 3]
                assert len(set(indices[method])) == 12
                yield dict(pool="mixed", method=method, seed=seed, indices=indices[method])


def check_blocks(buckets):
    from collections import Counter

    for a, b, c in zip(*(buckets[m] for m in METHODS), strict=True):
        assert a["indices"][1:] == b["indices"][1:]
        assert a["first_index"] != b["first_index"] < 19
        assert min(c["indices"]) >= 372
    assert Counter(r["first_index"] for r in buckets["mixed"]) == {i: ROUNDS for i in range(19)}
