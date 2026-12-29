"""Offline recount, checked export, and optional native replay of the start experiment."""

import argparse
import collections
import gzip
import hashlib
import itertools
import json
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from followup import verify_native
from graphs import graph_key, history
from replay import canonical, check_exact, order_key, stopped, wider
from run_arms import digest, save
from split_check import classify
from start_sets import POOLS, METHODS, pools, schedule, selected, mask
from starts.run_arms import check

EVIDENCE = ROOT / "evidence" / "starts.json.gz"


def collect(directory):
    m = json.loads((directory / "manifest.json").read_bytes())
    for name, expected in m["files"].items():
        assert digest(ROOT / name) == expected, name
    trials = [json.loads((directory / f"trial-{i:03d}.json").read_bytes()) for i in range(144)]
    assert [t["job"] for t in trials] == m["plan"]
    exact = []
    for p in sorted(directory.glob("check-*.json")):
        if stopped():
            raise SystemExit("Incomplete export")
        exact.append(json.loads(p.read_bytes()))
    return dict(long=m["long"], trials=trials, exact=exact)


def export(data):
    if EVIDENCE.exists():
        assert json.loads(gzip.decompress(EVIDENCE.read_bytes())) == data
        return
    payload = json.dumps(data, separators=(",", ":")).encode()
    tmp = EVIDENCE.with_suffix(".part")
    tmp.write_bytes(gzip.compress(payload, mtime=0))
    assert json.loads(gzip.decompress(tmp.read_bytes())) == data
    tmp.replace(EVIDENCE)


def recount(data, rebuild=False, probes=None):
    past = history()
    sets = pools(past, None if rebuild else data["long"])
    assert sets["long"] == data["long"]
    old = {line.split()[1] for line in (ROOT / "seeds.txt").read_text().splitlines()}
    known = old.union(sets["long"], sets["survivor"])
    exclude = {graph_key(canonical(s)) for s in known} | past[2].keys()
    known_orders = {order_key(canonical(s)) for s in known} | past[1].keys()
    buckets = collections.defaultdict(list)
    labels = set()
    observations = collections.defaultdict(set)
    for job, rec in zip(schedule(sets), data["trials"], strict=True):
        if stopped():
            raise SystemExit("Incomplete recount")
        check(rec, job, past, sets)
        starts = selected(job, sets)
        parents = list(map(mask, starts))
        distances = [(a ^ b).bit_count() for a, b in itertools.combinations(parents, 2)]
        hits = rec["hits"]
        routes = {canonical(s) for _, s, *_ in hits}
        for s in routes:
            observations[graph_key(s)].add(wider(s))
        labels.update((s, o) for o, s, *_ in hits)
        first = next((t for _, s, t, _, _ in hits if graph_key(canonical(s)) not in exclude), None)
        record = dict(
            seed=job["seed"],
            cpu=rec["cpu"],
            cells=rec["cells"],
            closest=min(distances),
            repeats=len(set(parents)) < 12,
            first=hits[0][2] if hits else None,
            first_new=first,
            occurrences=len(hits),
            routes=routes,
            new={graph_key(s) for s in routes} - exclude,
        )
        buckets[job["pool"] + "-" + job["method"]].append(record)
        buckets["all"].append(record)
    raw = {}
    for rec in data["exact"]:
        item = rec.copy()
        route = item.pop("route")
        key = (route, item["origin"])
        assert key not in raw and item["status"] in {"word", "capped", "dead"}
        assert 0 <= item["nodes"] <= 1_000_000
        if item["status"] == "word":
            check_exact(route, item, False)
        raw[key] = item
    assert labels == raw.keys()
    diagnostic = {}
    if probes:
        probes.mkdir(exist_ok=True)
        representatives = {}
        for s in sorted({canonical(s) for s, o in labels}):
            g = graph_key(s)
            if g not in exclude:
                representatives.setdefault(g, s)
        for i, (g, s) in enumerate(representatives.items(), 1):
            if stopped():
                raise SystemExit("Incomplete two-exit check. Preserve the cache.")
            dest = probes / (hashlib.sha256(s.encode()).hexdigest() + ".json")
            if not dest.exists():
                save(dest, [s, *classify(s)])
            route, status, rounds = json.loads(dest.read_bytes())
            assert route == s and status in {
                "both_exits",
                "combined",
                "later",
                "undecided",
                "connected",
            }
            diagnostic[g] = status
            if i % 250 == 0:
                print("Two-exit check", i, "of", len(representatives), flush=True)
        for (s, _), item in raw.items():
            status = diagnostic.get(graph_key(canonical(s)))
            if status == "connected":
                assert item["status"] != "dead"
            if status in {"both_exits", "combined", "later"}:
                assert item["status"] != "word"

    def summarise(rows):
        routes = set().union(*(r["routes"] for r in rows))
        graphs = {graph_key(s) for s in routes}
        orders = {order_key(s) for s in routes}
        fresh = graphs - exclude
        assert fresh == set().union(*(r["new"] for r in rows))
        seconds = sum(r["cpu"] for r in rows)
        found = [r["first"] for r in rows if r["first"] is not None]
        new = [r["first_new"] for r in rows if r["first_new"] is not None]
        return dict(
            trials=len(rows),
            attempts=len(rows) * 240000,
            cpu=round(seconds, 3),
            median_min_distance=statistics.median(r["closest"] for r in rows),
            repeated_starts=sum(r["repeats"] for r in rows),
            mean_cells=round(statistics.mean(r["cells"] for r in rows), 2),
            success=len(found),
            fresh_trials=len(new),
            median_first=statistics.median(found) if found else None,
            median_first_new=statistics.median(new) if new else None,
            occurrences=sum(r["occurrences"] for r in rows),
            spellings=len(routes),
            orders=len(orders),
            new_orders=len(orders - known_orders),
            graphs=len(graphs),
            absent_from_archive=len(graphs - past[2].keys()),
            fresh=len(fresh),
            two_exit=dict(collections.Counter(diagnostic[g] for g in fresh)) if probes else None,
            outside_only=sum(observations[g] == {True} for g in fresh),
            fresh_per_cpu_hour=round(3600 * len(fresh) / seconds, 1),
        )

    summary = {tag: summarise(rows) for tag, rows in buckets.items()}
    paired = {}
    for pool in POOLS:
        left, right = [buckets[pool + "-" + method] for method in METHODS]
        counts = collections.Counter()
        for a, b in zip(left, right, strict=True):
            assert a["seed"] == b["seed"]
            delta = len(b["new"]) - len(a["new"])
            counts["spread" if delta > 0 else "random" if delta < 0 else "tie"] += 1
        ga = set().union(*(r["new"] for r in left))
        gb = set().union(*(r["new"] for r in right))
        paired[pool] = dict(
            counts, common=len(ga & gb), random_only=len(ga - gb), spread_only=len(gb - ga)
        )
    return (
        dict(
            summary=summary,
            paired=paired,
            exact=dict(collections.Counter(i["status"] for i in raw.values())),
            max_nodes=max(i["nodes"] for i in raw.values()),
            excluded_start_or_archive_keys=len(exclude),
        ),
        raw,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", type=Path)
    parser.add_argument("--rebuild-pool", action="store_true")
    parser.add_argument("--native", type=Path, metavar="CACHE")
    parser.add_argument("--probe", type=Path, metavar="CACHE")
    args = parser.parse_args()
    data = (
        collect(args.collect)
        if args.collect
        else json.loads(gzip.decompress(EVIDENCE.read_bytes()))
    )
    report, raw = recount(data, args.rebuild_pool, args.probe)
    print(json.dumps(report, sort_keys=True), flush=True)
    if args.native:
        args.native.mkdir(exist_ok=True)
        if not verify_native(raw, args.native):
            print("Native replay incomplete. Preserve the cache.")
            return
        print("Native replay complete", len(raw), flush=True)
    if args.collect:
        export(data)
        print("Exported", digest(EVIDENCE), flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
