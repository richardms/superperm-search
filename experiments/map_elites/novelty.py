"""Recount fixed-budget paired selection trials, with optional native verification."""

import argparse
import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from followup import verify_native
from graphs import graph_key, history
from replay import canonical, check_exact, order_key
from run_arms import check, digest, plan
from split_check import classify


def collect(directory):
    manifest = json.loads((directory / "manifest.json").read_bytes())
    assert manifest["plan"] == plan()
    for name, expected in manifest["files"].items():
        assert digest(ROOT / name) == expected, name
    runs = [
        json.loads((directory / f"trial-{i:03d}.json").read_bytes()) for i in range(len(plan()))
    ]
    exact = [json.loads(p.read_bytes()) for p in sorted(directory.glob("check-*.json"))]
    return dict(trials=runs, exact=exact)


def recount(data):
    past = history()
    _, old_orders, old_graphs = past
    stats = collections.defaultdict(collections.Counter)
    routes = collections.defaultdict(set)
    paired = collections.defaultdict(dict)
    labels = set()
    for rec, job in zip(data["trials"], plan(), strict=True):
        check(rec, job, past)
        a, b, seed, _, fixed = job
        hits = rec["hits"]
        paired[seed][a] = rec
        labels.update((s, o) for o, s, _, _ in hits)
        for tag in (str(a), f"{b}-{a}"):
            stats[tag].update(
                trials=1,
                changed=rec["changed"],
                affected=int(rec["changed"] > 0),
                attempts=fixed,
                cpu=rec["cpu"],
                occurrences=len(hits),
                successful=int(bool(hits)),
            )
            routes[tag].update(canonical(h[1]) for h in hits)
    raw = {}
    for rec in data["exact"]:
        item = rec.copy()
        s = item.pop("route")
        o = item["origin"]
        assert (s, o) not in raw and item["status"] in {"word", "dead", "capped"}
        if item["status"] == "word":
            check_exact(s, item, False)
        raw[s, o] = item
    assert labels == raw.keys()
    outcomes = collections.Counter(r["status"] for r in raw.values())
    all_routes = routes["3"] | routes["4"]
    splits = {s: classify(s)[0] for s in sorted(all_routes)}
    assert "isolated" not in splits.values()
    for (s, _), r in raw.items():
        split = splits[canonical(s)]
        if split == "connected":
            assert r["status"] != "dead"
        elif split != "undecided":
            assert r["status"] != "word"
    pairs = collections.Counter()
    for group in paired.values():
        control, test = group[3], group[4]
        # Neither arm changes the search before the first survivor.
        assert control["hits"][:1] == test["hits"][:1]
        if not test["changed"]:
            assert test["hits"] == control["hits"] and test["summary"] == control["summary"]

        def keys(rec):
            return {graph_key(canonical(s)) for _, s, _, _ in rec["hits"]}

        delta = len(keys(test)) - len(keys(control))
        pairs["more" if delta > 0 else "less" if delta < 0 else "tie"] += 1

    def measures(spellings):
        orders = {order_key(s) for s in spellings}
        graphs = {graph_key(s) for s in spellings}
        remaining = {graph_key(s) for s in spellings if splits[s] == "undecided"}
        return dict(
            spellings=len(spellings),
            orders=len(orders),
            graphs=len(graphs),
            new_orders=len(orders - old_orders.keys()),
            new_graphs=len(graphs - old_graphs.keys()),
            undecided_graphs=len(remaining),
        )

    for tag, counts in stats.items():
        counts.update(measures(routes[tag]))
        for metric in ("orders", "graphs", "new_orders", "new_graphs"):
            counts[metric + "_per_cpu_hour"] = round(counts[metric] * 3600 / counts["cpu"], 1)
    baseline = set(map(graph_key, routes["3"]))
    discounted = set(map(graph_key, routes["4"]))
    overlap = dict(
        common=len(baseline & discounted),
        control_only=len(baseline - discounted),
        discounted_only=len(discounted - baseline),
    )
    return (
        dict(
            arms=dict(stats),
            paired_graph_counts=dict(pairs),
            union=measures(all_routes),
            overlap=overlap,
            exact=dict(outcomes),
        ),
        raw,
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--collect", type=Path, help="Check completed trial directory and export evidence"
    )
    parser.add_argument(
        "--native", action="store_true", help="Independently replay labelled verdicts"
    )
    args = parser.parse_args()
    out = ROOT / "evidence" / "novelty.json"
    data = collect(args.collect) if args.collect else json.loads(out.read_bytes())
    report, raw = recount(data)
    print(json.dumps(report, sort_keys=True), flush=True)
    if args.native:
        if not verify_native(raw):
            raise SystemExit("Verification incomplete")
        print("Native verification complete", len(raw))
    if args.collect:
        if out.exists():
            assert json.loads(out.read_bytes()) == data
        else:
            with out.open("x", encoding="utf-8", newline="\n") as f:
                json.dump(data, f, indent=1)
                f.write("\n")
            assert json.loads(out.read_bytes()) == data
