"""Codex #223: graph-separated two-region pilot, not a full sweep.

Each pair is chosen deterministically without reference to solve outcomes.
The shared-2-cycle graph separation is a sampling design, not a restriction
that the joins in the regional SAT model must obey.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import random

import lagrange_sweep as sweep

SIZE = 75
TARGET = 5904
SEED = 1


def separated_pairs(nb):
    """Four of the eight #223 seed centres, with a separate region of 75."""
    for a in sorted(nb)[::180]:
        left = sweep.region_of(a, SIZE, nb, SEED)
        # Multi-source distances in the full neighbour graph.
        distance = dict.fromkeys(left, 0)
        queue = collections.deque(sorted(left))
        while queue:
            u = queue.popleft()
            for v in sorted(nb[u]):
                if v not in distance:
                    distance[v] = distance[u] + 1
                    queue.append(v)
        allowed = {v for v in nb if distance.get(v, len(nb)) >= 2}
        induced = {v: nb[v] & allowed for v in allowed}
        # The farthest centre from A, breaking ties lexicographically.
        b = min(allowed, key=lambda v: (-distance.get(v, len(nb)), v))
        right = sweep.R.region_around(b, SIZE, induced, random.Random(f"separate:{SEED}:{a}:{b}"))
        if len(left) != SIZE or len(right) != SIZE or left & right or any(nb[v] & right for v in left):
            raise ValueError("cannot build the specified separated pair")
        yield a, b, left, right


def run(seconds):
    nb = sweep.R.neighbours(7)
    word = sweep.RL.published()[0]
    route = sweep.R.route_of(word, 7)
    if len(word) != 5905 or len(route) != 5040 or sweep.R.string_of(route) != word:
        raise ValueError("unexpected parent")
    parent = hashlib.sha256(word.encode()).hexdigest()
    for a, b, left, right in separated_pairs(nb):
        result = sweep.one(route, left | right, TARGET, seconds)
        yield dict(parent=parent, seed=SEED, a=a, b=b, target=TARGET,
                   cap=4, seconds_limit=seconds, left=sorted(left), right=sorted(right), **result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, default=60)
    args = parser.parse_args()
    if args.seconds <= 0:
        parser.error("seconds must be positive")
    for row in run(args.seconds):
        print(json.dumps(row, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
