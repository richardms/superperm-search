"""Sound whole-loop finish precheck: every off-path 1-cycle needs root reachability.

Use: python experiments/wall/root_reachability.py problems.jsonl[.gz]
Writes JSON lines only for the input routes proved dead by a disconnected cut.
Passing this necessary test says nothing about the existence of a finish.
"""
from __future__ import annotations

from collections import deque
import gzip
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm.kernel import tables
from superperm.routes import lay


def rootless_cycles(text: str, n: int = 7, start=0) -> list[int]:
    """All 1-cycles disconnected from the main path using every usable whole loop.

    A usable loop touches at most one main-path 1-cycle and uses none of
    the route's forbidden 2-cycles.  Any genuine tree finish uses a subset
    of these loops. An isolated off-path cycle is also unreachable.
    Invalid/revisiting routes are rejected, not confused with a certificate.
    """
    path = lay(text, n, start)
    if path is None:
        raise ValueError("main path revisits a 1-cycle")
    t = tables(n)
    on = set(path.cycles)
    forbidden = path.forbidden
    incident = [[] for _ in range(t.n_cycles)]
    loops = {}
    for i, row in enumerate(t.tc_cycles):
        if i in forbidden:
            continue
        members = tuple(map(int, row))
        if sum(c in on for c in members) > 1:
            continue
        loops[i] = members
        for c in members:
            incident[c].append(i)
    reached = set(on)
    todo = deque(on)
    used = set()
    while todo:
        c = todo.popleft()
        for i in incident[c]:
            if i in used:
                continue
            used.add(i)
            for v in loops[i]:
                if v not in reached:
                    reached.add(v)
                    todo.append(v)
    return sorted(set(range(t.n_cycles)) - reached)


def main(filename: str) -> None:
    opener = gzip.open if filename.endswith(".gz") else open
    with opener(filename, "rt") as f:
        for line in f:
            row = json.loads(line)
            cut = rootless_cycles(row["route"])
            if cut:
                print(json.dumps(dict(row, rootless_cycles=cut)))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: root_reachability.py problems.jsonl[.gz]")
    main(sys.argv[1])
