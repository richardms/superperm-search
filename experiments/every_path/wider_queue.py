"""Reconcile the starting queue of #155, before any later solver passes.

From main, with a separate claude/mixed-finish checkout at
e1170ef27b643defbeba7d6443a3518788623a7f, run

    python experiments/every_path/wider_queue.py /path/to/research > groups.jsonl

The original queue groups only where same_problem_as was recorded. For
unrestricted whole-loop finishing, equal occupied cycles and usable loops
give identical cover options and connectivity constraints at every row count.
Compare the stored direction only. Other equivalences may still exist.

Each line maps one group to all its original routes. "covered" means #137
already has completed negatives for all of them. Match later passes by route.
A cap is never an exclusion. Rebuild any positive witness on each member.
"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path


def reconcile(records, negatives, signature):
    groups = defaultdict(list)
    jobs = {}
    marked = set()
    queued = set()
    for row in records:
        if row["settle"] != "open":
            continue
        route = row["route"]
        if route in marked or route in queued:
            raise ValueError(f"duplicate route: {route}")
        if row.get("any_finish"):  # Direct and same-problem markers, both checked below.
            marked.add(route)
            continue
        queued.add(route)
        key = signature(route)
        job = row.get("same_problem_as", route)
        if jobs.setdefault(job, key) != key:
            raise ValueError(f"inconsistent stored group: {job}")
        groups[key].append(route)

    if not marked <= negatives or not negatives <= marked | queued:
        raise ValueError("archive matches disagree with the starting list")
    if any(job not in groups[key] for job, key in jobs.items()):
        raise ValueError("missing representative")

    covered = set()
    for key, members in groups.items():
        hits = negatives.intersection(members)
        if hits:
            if len(hits) != len(members):
                raise ValueError(f"partial archive match: {members[0]}")
            covered.add(key)

    remaining = sum(key not in covered for key in jobs.values())
    print("Before archive comparison (paths, stored jobs, same-direction groups):",
          len(queued), len(jobs), len(groups), file=sys.stderr)
    print("After archive comparison:", len(queued - negatives),
          remaining, len(groups) - len(covered), file=sys.stderr)
    for key, members in groups.items():
        yield dict(rep=members[0], members=members, covered=key in covered)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.research.resolve() / "experiments/every_path"))
    from loop_groups import signature
    from wider_verdicts import WIDER, matches, records

    negatives = {m["route"] for m in matches()}
    for group in reconcile(records(WIDER), negatives, signature):
        print(json.dumps(group))
