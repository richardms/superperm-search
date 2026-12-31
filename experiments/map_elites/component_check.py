"""Independent unrooted decision procedure for one fixed main path.

A vertex is a connected component, represented by a bit set of incident loops.
Contraction forbids all loops touching two of the merged components. Each
branch chooses the first included edge at a minimum-degree component.
"""

import collections
import json
import sys
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import verify as v

INCIDENT = [0] * 720
for q, arc in enumerate(v.arcs):
    for c in arc:
        INCIDENT[c] |= 1 << q
assert all(m.bit_count() == 7 for m in INCIDENT)


def contract(masks):
    merged = duplicate = 0
    for mask in masks:
        duplicate |= merged & mask
        merged |= mask
    return merged, duplicate


def decide(marked, banned, cap=100_000):
    assert marked and (720 - len(marked)) % 5 == 0
    merged, duplicate = contract(INCIDENT[i] for i in marked)
    groups = [merged] + [m for i, m in enumerate(INCIDENT) if i not in marked]
    live = ((1 << 840) - 1) & ~duplicate & ~sum(1 << q for q in banned)
    nodes = branches = 0
    stack = []

    def dfs(parts, available):
        nonlocal nodes, branches
        if len(parts) == 1:
            return "connected"
        if nodes == cap:
            return "capped"
        nodes += 1
        best = None
        degree = 841
        for part in parts:
            options = part & available
            if not options:
                return "dead"
            n = options.bit_count()
            if n < degree:
                best, degree = options, n
        if degree > 1:
            branches += 1
        while best:
            bit = best & -best
            best ^= bit
            # Try the first available choice. Exclude it on later branches.
            available ^= bit
            join, rest = [], []
            for part in parts:
                (join if part & bit else rest).append(part)
            assert len(join) == 6
            new, lost = contract(join)
            rest.append(new)
            stack.append(bit.bit_length() - 1)
            result = dfs(rest, available & ~lost)
            if result != "dead":
                return result
            stack.pop()
        return "dead"

    status = dfs(groups, live)
    return dict(
        status=status, nodes=nodes, branches=branches, loops=stack if status == "connected" else []
    )


def check(route, origin, score=20, cap=100_000):
    marked, banned, _ = v.check(0, 144, origin, route, score, score, positive=False)
    return decide(marked, banned, cap)


def bounded_check(route, origin):
    # Changing the initial permutation renames the alphabet. It changes the
    # tie order in the decision tree without changing feasibility.
    spent = 0
    for label, limit in ((0, 3000), (2701, 3000), (1901, 10000), (origin, 500000)):
        result = check(route, label, cap=limit)
        spent += result["nodes"]
        if result["status"] != "capped":
            break
    return dict(origin=label, work=spent, **result)


def main():
    assert __debug__
    # Use a known completion as a positive control by restricting the
    # available loops to a witnessed forest for each of 14 routes.
    library = json.loads((ROOT / "library.json").read_bytes())
    positive = 0
    for s, forests in library.items():
        m, b, _ = v.check(0, 144, 0, s, 10, 10, positive=False)
        for forest in forests:
            got = decide(m, b | (set(range(840)) - set(forest)))
            assert got["status"] == "connected" and set(got["loops"]) == set(forest)
            positive += 1
    assert positive == 92
    parents = json.loads((ROOT / "proofs.json").read_bytes())["proofs"]
    for p in parents:
        assert check(p["route"], p["origin"])["status"] == "dead"
    data = json.loads((ROOT / "evidence" / "pilot.json").read_bytes())
    counts = collections.Counter()
    from replay import canonical

    cases = {canonical(s): r for s, r in data["exact"].items()}
    for s, r in sorted(cases.items(), key=lambda item: -item[1]["nodes"]):
        request = os.environ.get("PCSHARE_REQUEST")
        if request and Path(request).exists():
            print("Verification incomplete. Restart the independent check from the first case.")
            return
        result = bounded_check(s, r["origin"])
        counts[result["status"]] += 1
        print(sum(counts.values()), s, result["status"], result["work"], flush=True)
        if result["status"] != "capped":
            assert result["status"] == r["status"] == "dead", (s, result)
    print(positive, "positive controls, nine blocked parents, pilot", dict(counts))
    assert counts["dead"] == 56


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
