"""Small reproducible common-fragment pilot, not the whole-cycle #199 campaign.

Run from repository root:
    python -m experiments.path_relink.common_pilot --seconds 10
"""
import argparse
from collections import Counter
from hashlib import sha256
import itertools
import json
from pathlib import Path
from time import monotonic

from superperm.common_fragments import first_route, render, search, weight
from superperm.corpus import canonical
from superperm.routes import build_string


ROOT = Path(__file__).resolve().parents[2]


def fingerprint(word):
    return sha256(word.encode()).hexdigest()[:16]


def published():
    words = set()
    for row in map(json.loads, (ROOT / "data/cross_finish/every_finish_5905.jsonl").open()):
        for loops in row["finishes"]:
            word = build_string(row["route"], loops, 7, 0)
            assert word is not None and len(word) == 5905
            first_route(word, 7)
            words.add(canonical(word))
    assert len(words) == 98
    return sorted(words, key=fingerprint)


def cycle(p):
    return min(p[i:] + p[:i] for i in range(len(p)))


def greedy_nodes(a, b):
    """One explicit greedy whole-cycle cover for node-count comparison."""
    succ = dict(zip(b, b[1:]))
    edges = {tuple(sorted((cycle(p), cycle(q)))) for p, q in zip(a, a[1:])
             if succ.get(p) != q}
    cover = {p for p, q in edges if p == q}
    edges = {e for e in edges if not cover.intersection(e)}
    while edges:
        counts = Counter(p for e in edges for p in e)
        chosen = min(counts, key=lambda p: (-counts[p], p))
        cover.add(chosen)
        edges = {e for e in edges if chosen not in e}
    free = [cycle(p) in cover for p in a]
    nodes = sum(free) + sum(not x and (i == 0 or free[i-1])
                            for i, x in enumerate(free))
    return len(cover), nodes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, default=10)
    args = parser.parse_args()
    words = published()
    routes = [first_route(w, 7) for w in words]
    # No alignment optimisation: canonical orientations only. Pick the
    # lexicographically first closest pair in each nonempty distance band.
    valid = [render(r) == w and max(weight(p, q) for p, q in zip(r, r[1:])) <= 4
             for r, w in zip(routes, words)]
    adj = [set(zip(r, r[1:])) for r in routes]
    bands = [(1, 10), (11, 40), (41, 80), (81, 120), (121, 200), (201, 560)]
    best = {}
    for i, j in itertools.combinations(range(len(words)), 2):
        if not valid[i] or not valid[j]:
            continue
        d = len(adj[i] - adj[j])
        for lo, hi in bands:
            if lo <= d <= hi:
                k = (d, i, j)
                if (lo, hi) not in best or k < best[lo, hi]:
                    best[lo, hi] = k
    for band in bands:
        if band not in best:
            continue
        d, i, j = best[band]
        a, b = routes[i], routes[j]
        g, k = greedy_nodes(a, b)
        t0 = monotonic()
        out = search(a, b, words, 5905, 4, args.seconds)
        row = dict(band=band, a=fingerprint(words[i]), b=fingerprint(words[j]),
                   broken=d, greedy_cycles=g, cycle_nodes=k, common_nodes=out.nodes,
                   status=out.status, archived_tours=out.archived_tours,
                   seconds=round(monotonic()-t0, 3))
        assert out.nodes == d + 1
        if out.word is not None:
            row.update(word=out.word, length=len(out.word))
        print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
