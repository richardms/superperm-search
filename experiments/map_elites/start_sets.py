"""Three starting pools, each with uniform and farthest-first sampling."""

import heapq
import random
from pathlib import Path
from graphs import graph_key
from replay import canonical, results

ROOT = Path(__file__).resolve().parent
ARCHIVES = [
    "every_path/verdicts_value20_to_58_rows.jsonl.gz",
    "long_paths/verdicts_value20_59_to_66_rows.jsonl.gz",
    "long_paths/verdicts_value20_67_to_70_rows.jsonl.gz",
]
POOLS = ("original", "long", "survivor")
METHODS = ("random", "spread")


def fresh_pool(exclude):
    """Use harder rejected cases in three published length bands."""
    used = set(exclude)
    pool = []
    for name in ARCHIVES:
        path = ROOT.parents[1] / "data" / name
        ranked = heapq.nsmallest(
            1024,
            (
                (-r["steps"], r["route"])
                for r in results(path)
                if r["value"] == 20 and r["result"] == "dead" and r.get("steps") is not None
            ),
        )
        count = 0
        for _, s in ranked:
            key = graph_key(canonical(s))
            if key in used:
                continue
            pool.append(s)
            used.add(key)
            count += 1
            if count == 96:
                break
        assert count == 96
    return pool


def pools(past, saved=None):
    counts, _, graphs = past
    old = [line.split()[1] for line in (ROOT / "seeds.txt").read_text().splitlines()]
    assert len(old) == 282
    prior = {graph_key(canonical(s)) for s in old}
    seen = {}
    for s in sorted(counts):
        seen.setdefault(graph_key(s), s)
    assert len(seen) == len(graphs) == 372
    fresh = fresh_pool(prior | graphs.keys()) if saved is None else saved
    keys = {graph_key(canonical(s)) for s in fresh}
    assert len(keys) == len(fresh) == 288 and not keys.intersection(prior | graphs.keys())
    return dict(original=old[9:], long=fresh, survivor=list(seen.values()))


def mask(s):
    _, occupied, usable = graph_key(canonical(s))
    # Each byte is either 0 or 1. XOR popcount measures the exact Hamming distance.
    return int.from_bytes(occupied + usable, "big")


def choose(pool, seed, method):
    rng = random.Random(seed)
    first = rng.randrange(len(pool))
    if method == "random":
        return [first] + [rng.randrange(len(pool)) for _ in range(11)]
    assert method == "spread"
    masks = [mask(s) for s in pool]
    order = list(range(len(pool)))
    rng.shuffle(order)
    selected = [first]
    nearest = [1561] * len(pool)
    for _ in range(11):
        latest = masks[selected[-1]]
        nearest = [min(d, (latest ^ x).bit_count()) for d, x in zip(nearest, masks)]
        pick = max(order, key=nearest.__getitem__)
        assert nearest[pick] > 0
        selected.append(pick)
    return selected


def schedule(by_pool):
    methods = [(p, m) for p in POOLS for m in METHODS]
    for i in range(24):
        seed = 510000001 + 37 * i
        for j in range(6):
            p, m = methods[(i + j) % 6]
            yield dict(pool=p, method=m, seed=seed, indices=choose(by_pool[p], seed, m))


def selected(job, by_pool):
    return [by_pool[job["pool"]][i] for i in job["indices"]]
