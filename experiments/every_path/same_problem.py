"""Main paths whose finish problems are identical, one representative each (issue 135).

Two main paths with the same 1-cycles on the path and the same usable loops (both read in the path's own direction
from the fixed start) give the SAT finisher exactly the same instance, with or without a barred symbol, so one
verdict holds for all members of a group.  Codex's experiments/every_path/loop_groups.py (pull request 137) also
groups across both reading directions, which merges more.

usage: same_problem.py IN.jsonl REPS.jsonl MAP.jsonl     (MAP: one line per group, rep and members)
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments" / "never_hop"))
sys.path.insert(0, str(ROOT))
from whole import problem  # noqa: E402


def key(text: str) -> str:
    p = problem(text, ())
    if p is None:
        return "none:" + text
    use, hm, on = p
    return hashlib.sha256(on.tobytes() + b"|" + use.astype("int64").tobytes()).hexdigest()


if __name__ == "__main__":
    src, reps, mp = sys.argv[1:4]
    groups, order = {}, []
    for x in open(src):
        d = json.loads(x)
        k = key(d["route"])
        if k not in groups:
            groups[k] = []
            order.append((k, d))
        groups[k].append(d["route"])
    with open(reps, "w") as f1, open(mp, "w") as f2:
        for k, d in order:
            f1.write(json.dumps(d) + "\n")
            f2.write(json.dumps(dict(rep=d["route"], members=groups[k])) + "\n")
    print(sum(len(v) for v in groups.values()), "main paths,", len(groups), "groups")
