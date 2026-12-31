"""Diagnose fixed survivors by testing both exits at a degree-two component.

No new paths are generated. A failed probe can rule out that loop for this
path. A probe that stalls is inconclusive, even if many other probes fail.
"""

import collections
import hashlib
import os
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import verify as v
from component_check import INCIDENT, contract
from replay import canonical, diversity, order_key, results, stopped


def close(parts, live, take=0):
    """Return None on isolation, otherwise the state after all forced joins."""
    while len(parts) > 1:
        if not take:
            for part in parts:
                options = part & live
                if not options:
                    return None
                if options.bit_count() == 1:
                    take = options
                    break
            else:
                return parts, live
        assert take.bit_count() == 1 and take & live
        join, rest = [], []
        for m in parts:
            (join if m & take else rest).append(m)
        assert len(join) == 6
        merged, lost = contract(join)
        live &= ~lost
        parts = rest + [merged]
        take = 0
    return parts, live


def initial(marked, banned):
    root, duplicate = contract(INCIDENT[i] for i in marked)
    parts = [root] + [m for i, m in enumerate(INCIDENT) if i not in marked]
    live = ((1 << 840) - 1) & ~duplicate & ~sum(1 << q for q in banned)
    return close(parts, live)


def diagnose(marked, banned):
    state = initial(marked, banned)
    rounds = 0
    while state is not None:
        parts, live = state
        if len(parts) == 1:
            return "connected", rounds
        pairs = {m & live for m in parts if (m & live).bit_count() == 2}
        tested = failed = 0
        for pair in sorted(pairs):
            remaining = pair & ~tested
            while remaining:
                choice = remaining & -remaining
                tested |= choice
                remaining ^= choice
                if close(parts, live, choice) is None:
                    failed |= choice
            if pair & failed == pair:
                return ("both_exits" if not rounds else "later"), rounds + 1
        if not failed:
            return "undecided", rounds
        # All failed inclusions were tested against the same state. They can
        # be forbidden together. A fresh propagation may expose new pairs.
        rounds += 1
        state = close(parts, live & ~failed)
    return ("isolated" if not rounds else "combined" if rounds == 1 else "later"), rounds


def classify(route, score=20):
    marked, banned, _ = v.check(0, 144, 0, route, score, score, positive=False)
    return diagnose(marked, banned)


def main():
    assert __debug__
    start = time.monotonic()
    # Unrestricted positive controls. A stalled probe is acceptable here.
    for route in json.loads((ROOT / "library.json").read_bytes()):
        assert classify(route, 10)[0] in {"connected", "undecided"}
    parents = json.loads((ROOT / "proofs.json").read_bytes())["proofs"]
    for p in parents:
        assert classify(p["route"])[0] == "isolated"
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input", type=Path, help="Follow-up JSON lines archive, otherwise check the pilot"
    )
    parser.add_argument("--cache", type=Path, help="Directory for per-spelling results")
    args = parser.parse_args()
    if args.cache:
        args.cache.mkdir(exist_ok=True)
    if args.input:
        records = results(args.input)
    else:
        records = [json.loads((ROOT / "evidence" / "pilot.json").read_bytes())]
    cases = collections.defaultdict(set)
    for record in records:
        for s, item in record["exact"].items():
            cases[canonical(s)].add(item["status"])
    buckets = collections.defaultdict(set)
    for i, route in enumerate(sorted(cases), 1):
        if stopped():
            print("Incomplete. Reuse the cache to continue.")
            return
        key = hashlib.sha256(route.encode()).hexdigest()
        dest = args.cache / ("split-" + key + ".json") if args.cache else None
        if dest and dest.exists():
            saved, status, rounds = json.loads(dest.read_bytes())
            assert route == saved
        else:
            status, rounds = classify(route)
            if dest:
                tmp = dest.with_suffix(".part")
                tmp.write_text(json.dumps([route, status, rounds]))
                assert json.loads(tmp.read_bytes()) == [route, status, rounds]
                os.replace(tmp, dest)
        assert status in {"both_exits", "combined", "later", "connected", "undecided"}
        if status == "connected":
            assert "dead" not in cases[route]
        elif status != "undecided":
            assert "word" not in cases[route]
        buckets[status].add(route)
        if i % 250 == 0:
            print("Tested", i, "of", len(cases), flush=True)
    report = {k: diversity(routes) for k, routes in buckets.items()}
    # Check whether any path order occurs in more than one outcome bucket.
    report["all"] = diversity(cases)
    frequency = collections.Counter()
    for routes in buckets.values():
        frequency.update(set(map(order_key, routes)))
    report["orders_in_multiple_buckets"] = sum(n > 1 for n in frequency.values())
    print(json.dumps(report, sort_keys=True))
    if not args.input:
        assert {k: len(rows) for k, rows in buckets.items()} == dict(
            both_exits=32, combined=4, later=9, undecided=11
        )
    print(
        "Split check complete",
        len(cases),
        "seconds",
        round(time.monotonic() - start, 2),
        flush=True,
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
