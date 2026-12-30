"""Balanced, matched comparison on the previous two-exit-resistant problems."""

import gzip
import json
import random
from pathlib import Path

from graphs import graph_key, history
from replay import canonical
from run_arms import digest
from split_check import classify
from start_sets import choose

ROOT = Path(__file__).resolve().parents[1]
METHODS = ("random", "unique", "spread")
ROUNDS = 20


def make_inputs(stop):
    past = history()
    earlier = ROOT / "evidence" / "starts.json.gz"
    assert digest(earlier) == "1a071f99b16bb8e9868aa09755517106147232112df0d469feee036f52f98b35"
    data = json.loads(gzip.decompress(earlier.read_bytes()))
    reference = set(past[2])
    reference.update(graph_key(canonical(s)) for s in data["long"])
    for line in (ROOT / "seeds.txt").read_text().splitlines():
        reference.add(graph_key(canonical(line.split()[1])))
    assert len(reference) == 926
    for trial in data["trials"]:
        if stop():
            return
        reference.update(graph_key(canonical(s)) for _, s, *_ in trial["hits"])
    assert len(reference) == 1136
    pool = {}
    outcomes = {}
    for route in sorted(past[0]):
        if stop():
            return
        key = graph_key(route)
        outcome = classify(route)[0]
        passes = outcome == "undecided"
        assert outcome in {"both_exits", "later", "combined", "undecided"}
        assert outcomes.setdefault(key, passes) == passes
        if passes:
            pool.setdefault(key, route)
    assert len(outcomes) == 372 and len(pool) == 19
    assert set(pool) <= reference
    return past, list(pool.values()), reference


def distinct(pool, seed):
    # Consume the same uniform draws as the baseline, skipping every repeat.
    rng = random.Random(seed)
    picks = []
    while len(picks) < 12:
        i = rng.randrange(len(pool))
        if i not in picks:
            picks.append(i)
    return picks


def schedule(pool):
    # Scan independent seed values in order. Keep one per first route per round.
    assert len(pool) == 19
    seed = 620000000
    for wave in range(ROUNDS):
        seen = set()
        while len(seen) < 19:
            seed += 1
            first = random.Random(seed).randrange(19)
            if first in seen:
                continue
            seen.add(first)
            offset = (19 * wave + len(seen) - 1) % 3
            for j in range(3):
                method = METHODS[(offset + j) % 3]
                indices = distinct(pool, seed) if method == "unique" else choose(pool, seed, method)
                assert indices[0] == first and (method == "random" or len(set(indices)) == 12)
                yield dict(pool="resistant", method=method, seed=seed, indices=indices)
