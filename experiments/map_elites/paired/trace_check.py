"""Matched retrospective rankings on the same distinct deep two-edit candidates."""

from collections import Counter
import gzip
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from paired.plan import arguments, prepare, encode
from paired.recount import read_records, spelling, ARCHIVE, FINGERPRINTS, tokens
from paired.trace_plan import TRACE, build, masks
from paired.trace_worker import FIELDS
from paired.worker import HASH, sha
from run_arms import digest
from graphs import graph_key
import verify as v

SEEDS = 16
ARMS = ("random", "one", "two", "least_positive", "least")
WEIGHTS = ARCHIVE / "trace_weights.gz"
WEIGHTS_SHA = "0180cb099f11ed2bbe4072c8a25ca45f14af36f32cce1c32e80dce51b9412373"


def profile(s):
    occupied, ban, exits = v.check(0, 144, 0, s, 20, 20, positive=False)
    usable = {q for q in range(840) if q not in ban and len(occupied.intersection(v.arcs[q])) <= 1}
    seq = iter(exits)
    rows = [{v.lookup[next(seq)] for _ in range(int(t[0]))} for t in tokens(s)]
    assert next(seq, None) is None and set.union(*rows) == occupied
    return occupied, usable, rows


def weights(original, hit, targets):
    """Independent check from both full routes, using zero-based half-open row cuts."""
    before, live, old = original
    after, new_live, new = profile(hit[-1])
    changed = before ^ after
    changed_loops = live ^ new_live
    values = []
    offset = 0
    for start, end, text in (hit[:3], hit[3:6]):
        i, j = int(start), int(end)
        k = len(tokens(text))
        region = set.union(*old[i:j], *new[i + offset : i + offset + k])
        offset += k - (j - i)
        for vertices, loops in targets:
            w = len(region.intersection(changed, vertices))
            w += sum(not region.isdisjoint(v.arcs[q]) for q in changed_loops.intersection(loops))
            values.append(w)
    return values


def priorities(fields):
    both = [max((min(a, d), a + d), (min(b, c), b + c)) for a, b, c, d in fields]
    single = [[max(row[b], row[b + 2]) for row in fields] for b in (0, 1)]
    # Exploratory controls after seeing the primary comparison. First prefer
    # minimal positive overlap. Then allow no overlap at all.
    total = [sum(row) for row in fields]
    return single, both, [(x > 0, -x) for x in total], [-x for x in total]


def orders(scores, idx, seed):
    # Shared uniform tie priorities. No survivor labels or graph keys enter here.
    single, both, positive, least = scores
    rng = random.Random(20261230 + idx * SEEDS + seed)
    ties = [rng.getrandbits(64) for _ in both]
    branch = (idx + seed) % 2
    n = (len(both) + 3) // 4
    for score in (None, single[branch], both, positive, least):
        rank = ties if score is None else list(zip(score, ties))
        yield set(sorted(range(len(both)), key=rank.__getitem__, reverse=True)[:n])


def compare(parents, traces, ref, raw, stop):
    records = (ARCHIVE / "deep_pairs.gz").read_bytes()
    assert sha(records) == FINGERPRINTS["deep"]
    decisions = json.loads((ARCHIVE / "pair_checks.json").read_bytes())
    fresh = {graph_key(r["route"]): r for r in decisions if graph_key(r["route"]) not in ref}
    assert len(fresh) == 19 and all(
        r["native"]["status"] == r["independent"]["status"] == "dead" for r in fresh.values()
    )
    resistant = {g for g, r in fresh.items() if r["probe"] == "undecided"}
    assert len(resistant) == 1
    return measure(parents, traces, ref, raw, stop, read_records(records, 200000), fresh, resistant)


def measure(parents, traces, ref, raw, stop, records, fresh, resistant, branches=None):
    lines = iter(raw.splitlines())
    stats = Counter()
    wins = {name: Counter() for name in ARMS[1:]}
    unions = {name: [set() for _ in range(SEEDS)] for name in ARMS}
    survivors = {name: [0] * SEEDS for name in ARMS}
    possible = set()
    for idx, (parent, item, (_, arms)) in enumerate(zip(parents, traces, records, strict=True)):
        if stop():
            return
        counts, hits = arms[3]
        fields = []
        passed = []
        for i in range(counts[3]):
            *row, ok = map(int, next(lines).split())
            assert len(row) == 4 and min(row) >= 0 and ok in (0, 1)
            fields.append(row)
            if ok:
                passed.append(i)
        stats.update(dict(total=len(fields), passed=len(passed)))
        assert len(passed) == len(hits)
        if item is None:
            assert not any(map(any, fields))
            continue
        if branches and len(item["branches"]) != branches:
            continue
        new = {}
        if hits:
            targets = masks(item)
            original = profile(parent)
            for j, (i, hit) in enumerate(zip(passed, hits, strict=True)):
                key = spelling(hit[-1])[1]
                if key not in ref:
                    assert key in fresh
                    new[i] = key
                if not j or j == len(hits) - 1 or key not in ref:
                    assert fields[i] == weights(original, hit, targets)
                    stats["recomputed"] += 1
        possible.update(new.values())
        size = (len(fields) + 3) // 4
        stats.update(
            dict(
                parents=1,
                nonempty=int(bool(fields)),
                candidates=len(fields),
                selected=size,
                sources=int(bool(new)),
                escapes=int(bool(resistant.intersection(new.values()))),
            )
        )
        # Every possible ranking ties when no candidate passes. The selection
        # budget still counts. Random priorities are local to a parent and seed.
        if not passed:
            for counts in wins.values():
                counts["tie"] += SEEDS
            continue
        scores = priorities(fields)
        surviving = set(passed)
        for seed in range(SEEDS):
            baseline = None
            for arm, chosen in zip(ARMS, orders(scores, idx, seed), strict=True):
                assert len(chosen) == size
                survivors[arm][seed] += len(surviving & chosen)
                found = {v for k, v in new.items() if k in chosen}
                unions[arm][seed].update(found)
                if baseline is None:
                    baseline = len(found)
                else:
                    wins[arm][
                        (
                            "win"
                            if len(found) > baseline
                            else "loss" if len(found) < baseline else "tie"
                        )
                    ] += 1
    assert next(lines, None) is None
    stats.update(dict(possible=len(possible), resistant=len(resistant & possible)))
    return dict(
        stats=stats,
        vs_random=wins,
        arms={
            name: dict(
                survived=survivors[name],
                fresh=list(map(len, trials)),
                escapes=[len(resistant & s) for s in trials],
                ever=len(set.union(*trials)),
            )
            for name, trials in unions.items()
        },
    )


def main():
    args, dest, stop = arguments()
    if stop():
        return
    export = args.mode == "export"
    if export:
        payload = (dest / "parents.txt").read_bytes()
        keyfile = dest / "keys.json"
        assert digest(keyfile) == "c66ddae0009873557dd1f99f36ba0dbac706bd7b9a404590d3ec2796d88673a7"
        ref = {(20, b[:720], b[720:]) for b in map(bytes.fromhex, json.loads(keyfile.read_bytes()))}
        parents = [s.split()[0] for s in payload.decode().splitlines()]
    else:
        assert args.mode == "replay"
        base = prepare(stop)
        if not base:
            return
        parents, ref = base
        payload = encode(parents, stop)
        if not payload:
            return
    assert sha(payload) == HASH and len(ref) == 1161
    plan = build(parents, stop)
    if not plan:
        return
    traces, fields = plan
    assert sha(fields) == FIELDS and traces == json.loads(gzip.decompress(TRACE.read_bytes()))
    data = ((dest / "rank" / "linux-trials.gz") if export else WEIGHTS).read_bytes()
    raw = gzip.decompress(data)
    assert sha(raw) == WEIGHTS_SHA
    report = compare(parents, traces, ref, raw, stop)
    if report is None:
        return
    if export:
        if not WEIGHTS.exists():
            with WEIGHTS.open("xb") as f:
                f.write(data)
        assert gzip.decompress(WEIGHTS.read_bytes()) == raw
    print(json.dumps(report, sort_keys=True), flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
