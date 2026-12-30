"""Rebuild the reference and assignments, check one representative per loop problem."""

import argparse
import hashlib
import collections
import gzip
import itertools
import json
import os
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from resistant.plan import METHODS, ROUNDS, make_inputs, schedule
from starts.run_arms import check
from start_sets import mask, selected
from graphs import graph_key
from replay import canonical, order_key, stopped, wider, check_exact
from run_arms import save, digest
from split_check import classify
from component_check import bounded_check
import verify as v

ARCHIVE = ROOT / "evidence" / "resistant.jsonl.gz"
PROOFS = ROOT / "evidence" / "resistant_checks.json"


def analyse(path, pool, past, reference, stop):
    buckets = collections.defaultdict(list)
    labels = set()
    reps = {}
    scope = collections.defaultdict(set)
    with gzip.open(path, "rt", encoding="utf8") as f:
        for job, line in zip(schedule(pool), f, strict=True):
            if stop():
                return
            rec = json.loads(line)
            sets = {"resistant": pool}
            check(rec, job, past, sets)
            starts = selected(job, sets)
            masks = list(map(mask, starts))
            hits = rec["hits"]
            seen = set()
            first = None
            for o, s, t, *_ in hits:
                labels.add((s, o))
                spelling = canonical(s)
                g = graph_key(spelling)
                reps[g] = min(reps.get(g, spelling), spelling)
                scope[g].add(wider(spelling))
                seen.add(g)
                if first is None and g not in reference:
                    first = t
            item = dict(
                seed=job["seed"],
                first_index=job["indices"][0],
                subset=tuple(sorted(set(job["indices"]))),
                starts=len(set(masks)),
                cells=rec["cells"],
                distance=min((a ^ b).bit_count() for a, b in itertools.combinations(masks, 2)),
                cpu=rec["cpu"],
                hit_count=len(hits),
                keys=seen,
                new=seen - reference,
                first=first,
            )
            buckets[job["method"]].append(item)
            buckets["all"].append(item)
    assert len(buckets["all"]) == ROUNDS * 19 * 3
    for triple in zip(*(buckets[m] for m in METHODS), strict=True):
        assert len({r["seed"] for r in triple}) == 1
        assert len({r["first_index"] for r in triple}) == 1
    for method in METHODS:
        assert collections.Counter(r["first_index"] for r in buckets[method]) == {
            i: ROUNDS for i in range(19)
        }
    return buckets, labels, reps, scope


def solve(route, cache, stop, fresh):
    path = cache / (hashlib.sha256(route.encode()).hexdigest() + ".json")
    if path.is_file():
        rec = json.loads(path.read_bytes())
        assert rec["route"] == route
        return rec
    outcome, rounds = classify(route)
    native = v.finish(0, 144, 0, route, 20, cap=1_000_000)
    rec = dict(route=route, probe=outcome, rounds=rounds, native=native)
    if native["status"] == "word":
        check_exact(route, dict(origin=0, **native), False)
        save(cache.parent / "record.json", rec)
        print("Candidate saved for independent verification", flush=True)
        return
    if stop():
        return
    if fresh or outcome in {"undecided", "connected"} or native["status"] == "capped":
        rec["independent"] = bounded_check(route, 0)
    save(path, rec)
    return rec


def validate(rec, fresh):
    n = rec["native"]
    assert rec["probe"] in {"both_exits", "combined", "later", "undecided", "connected"}
    assert 0 <= n["nodes"] <= 1_000_000 and n["status"] in {"dead", "capped", "word"}
    if n["status"] == "word":
        check_exact(rec["route"], dict(origin=0, **n), False)
        assert rec["probe"] in {"undecided", "connected"}
    if fresh or rec["probe"] in {"undecided", "connected"} or n["status"] == "capped":
        result = rec["independent"]["status"]
        assert result in {"dead", "connected", "capped"}
        assert not (result == "connected" and n["status"] == "dead")
        assert not (result == "dead" and n["status"] == "word")
    if rec["probe"] == "connected":
        assert n["status"] != "dead"


def summary(analysis, proofs, reference):
    buckets, labels, reps, scope = analysis
    by_key = {graph_key(r["route"]): r for r in proofs}
    assert len(by_key) == len(proofs) and by_key.keys() == reps.keys()
    for key, rec in by_key.items():
        assert rec["route"] == reps[key]
        validate(rec, key not in reference)

    def union(rows):
        return set().union(*(r["new"] for r in rows))

    def count(rows):
        found = union(rows)
        seconds = sum(r["cpu"] for r in rows)
        observed = set().union(*(r["keys"] for r in rows))
        first = [r["first"] for r in rows if r["first"] is not None]
        return dict(
            trials=len(rows),
            edits=240000 * len(rows),
            occurrences=sum(r["hit_count"] for r in rows),
            keys=len(observed),
            fresh=len(found),
            fresh_trials=len(first),
            median_first=statistics.median(first) if first else None,
            mean_fresh=round(statistics.mean(len(r["new"]) for r in rows), 4),
            mean_distinct=round(statistics.mean(r["starts"] for r in rows), 3),
            starting_sets=len({r["subset"] for r in rows}),
            repeating_trials=sum(r["starts"] < 12 for r in rows),
            mean_cells=round(statistics.mean(r["cells"] for r in rows), 3),
            median_distance=statistics.median(r["distance"] for r in rows),
            cpu=round(seconds, 3),
            fresh_per_cpu_hour=round(3600 * len(found) / seconds, 2),
            probe=dict(collections.Counter(by_key[g]["probe"] for g in found)),
            cumulative=[len(union(rows[: len(rows) * i // 4])) for i in (1, 2, 3, 4)],
        )

    pairs = {}
    for left, right in itertools.combinations(METHODS, 2):
        a, b = buckets[left], buckets[right]
        deltas = [len(x["new"]) - len(y["new"]) for x, y in zip(a, b, strict=True)]
        pairs[left + "-" + right] = dict(
            wins=sum(d > 0 for d in deltas),
            ties=deltas.count(0),
            losses=sum(d < 0 for d in deltas),
            shared=len(union(a) & union(b)),
            left_only=len(union(a) - union(b)),
            right_only=len(union(b) - union(a)),
        )
    spellings = {canonical(s) for s, _ in labels}
    return dict(
        reference=len(reference),
        methods={m: count(buckets[m]) for m in (*METHODS, "all")},
        paired=pairs,
        labels=len(labels),
        spellings=len(spellings),
        orders=len({order_key(s) for s in spellings}),
        outside_only=sum(scope[g] == {True} for g in union(buckets["all"])),
        native=dict(collections.Counter(p["native"]["status"] for p in proofs)),
        max_nodes=max((p["native"]["nodes"] for p in proofs), default=0),
        independent=dict(
            collections.Counter(p["independent"]["status"] for p in proofs if "independent" in p)
        ),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path, nargs="?")
    p.add_argument("--pause-file", type=Path, action="append", default=[])
    p.add_argument("--export", action="store_true")
    args = p.parse_args()
    dest = args.directory.resolve() if args.directory else None

    def stop():
        return (
            stopped()
            or any(x.exists() for x in args.pause_file)
            or (
                dest
                and any(
                    x.exists()
                    for x in (dest / "PAUSE", dest.parent / "PAUSE", dest / "record.json")
                )
            )
        )

    if args.export:
        assert dest
    base = make_inputs(stop)
    if not base:
        return
    past, pool, reference = base
    data = dest / "linux-trials.gz" if args.export else ARCHIVE
    report = analyse(data, pool, past, reference, stop)
    if not report:
        return
    if dest:
        cache = dest / "decisions"
        cache.mkdir(exist_ok=True)
        proofs = []
        print("Checking", len(report[2]), "problems", file=sys.stderr, flush=True)
        for s in sorted(report[2].values()):
            if stop():
                return
            item = solve(s, cache, stop, graph_key(s) not in reference)
            if item is None:
                return
            proofs.append(item)
    else:
        proofs = json.loads(PROOFS.read_bytes())
    result = summary(report, proofs, reference)
    if args.export:
        if not ARCHIVE.exists():
            temp = ARCHIVE.with_suffix(".part")
            temp.write_bytes(data.read_bytes())
            assert digest(temp) == digest(data)
            os.replace(temp, ARCHIVE)
        if not PROOFS.exists():
            save(PROOFS, proofs)
    assert digest(ARCHIVE) == digest(data)
    assert json.loads(PROOFS.read_bytes()) == proofs
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
