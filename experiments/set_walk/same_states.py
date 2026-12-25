"""The main paths on file, one by one: is there another walk of the same cost, or a cheaper one, on the same states?

    python experiments/set_walk/same_states.py OUT.jsonl [PROCS 4] [SMALLEST SET 300]

A main path enters every 1-cycle of its set at one permutation (its state).  Joined by row steps as far as
possible, the states are the partition P(W) (section 4 of docs/set_walk.md), and the lemma gives
cost >= rows(P) + L(P) for every walk that keeps those states.  `tight_cuts` and `one_path` list every walk that
reaches this number.  This needs no list of partitions, so it also answers for the main paths that do not cut a
partition with the fewest rows (55 of the 91 known main paths of 5,905), though only for their own states.

One line a main path: rows of the walk, rows and L of P(W), the bound, the walks at the bound, and a verdict:

    "only this walk"       bound = cost, and the walk on file is the only walk of that cost on its states
    "other walks"          bound = cost, and there are others (on file or not: see not_on_file)
    "no cheaper walk"      bound = cost - 1 and no walk reaches it
    "CHEAPER WALK"         a walk below the cost on file
    "open"                 the bound is two or more below the cost and no walk reaches it, or a list ran out of time
"""
from __future__ import annotations

import json
import os
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cuts import _graph, one_path, partition_of, rows_of, tight_cuts  # noqa: E402
from rewalk import N, cost_of, lay  # noqa: E402
from run_sets import sets_on_file  # noqa: E402

SECONDS = float(os.environ.get("SET_WALK_SECONDS", 300))


def joined(part):
    """P(W): the rows of a main path joined by row steps wherever two of them are neighbours.

    A whole 2-cycle that the main path walks in pieces becomes one row again, entered where the first of its
    pieces is entered.
    """
    nxt = _graph()[2]
    states = [int(q) for _, run in part for q in run]
    have = set(states)
    after = {int(nxt[q]) for q in have}
    out, seen = [], set()
    for q in states:                                  # rows that begin somewhere
        if q in after or q in seen:
            continue
        run = []
        while q in have:
            run.append(q)
            seen.add(q)
            q = int(nxt[q])
        out.append((run[0], tuple(run)))
    for q in states:                                  # what is left are whole 2-cycles
        if q in seen:
            continue
        run = []
        while q not in seen:
            run.append(q)
            seen.add(q)
            q = int(nxt[q])
        assert len(run) == N - 1 and q == run[0]
        out.append((run[0], tuple(run)))
    assert len(seen) == len(have) == len(states)
    return out


def same_states(route: str, seconds: float = 300.0, threads: int = 1):
    own = partition_of(route)
    part = joined(own)
    prows = rows_of(part)
    base, levels, whole = tight_cuts(part, None, seconds, threads)
    cost, bound = cost_of(route), len(part) + base
    walks, timed_out = set(), not whole
    for t, confs in levels.items():
        for cuts in confs:
            answer, found = one_path(prows, cuts, base - t, every=True, seconds=seconds, workers=1)
            timed_out |= answer == "time"
            walks |= {(w[0], w[1]) for w in found}
    walks = sorted(walks)
    assert all(cost_of(w[1]) == bound and set(lay(w[1], N, 0).cycles) == set(lay(route, N, 0).cycles)
               for w in walks if w[0] == "1234567")
    if bound > cost:
        raise AssertionError(f"the lemma fails on {route}: bound {bound}, cost {cost}")
    if bound == cost:
        assert ("1234567", route) in walks or timed_out, "the walk on file must be in a complete list"
        verdict = "open" if timed_out else ("only this walk" if walks == [("1234567", route)] else "other walks")
    elif walks:
        verdict = "CHEAPER WALK"
    else:
        verdict = "open" if timed_out or bound < cost - 1 else "no cheaper walk"
    return {"route": route, "size": len(set(lay(route, N, 0).cycles)), "cost": cost, "rows": len(own),
            "rows_joined": len(part), "links": base, "bound": bound,
            "cuts_that_reach_the_bound": {t: len(v) for t, v in levels.items()}, "walks": walks,
            "complete": not timed_out, "verdict": verdict}


def _one(route):
    return same_states(route, SECONDS)


if __name__ == "__main__":
    out = Path(sys.argv[1])
    procs = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    smallest = int(sys.argv[3]) if len(sys.argv) > 3 else 300
    done = {json.loads(x)["route"] for x in out.open()} if out.exists() else set()
    todo = sorted({w[3] for S, walks in sets_on_file().items() if len(S) >= smallest for w in walks} - done,
                  key=lambda r: (-len(r), r))
    print(len(todo), "main paths to do", flush=True)
    with Pool(procs) as pool, out.open("a") as fh:
        for res in pool.imap_unordered(_one, todo):
            fh.write(json.dumps(res) + "\n")
            fh.flush()
            print(res["size"], "rows", res["rows"], res["rows_joined"], "L", res["links"], "bound", res["bound"], "cost",
                  res["cost"], "walks", len(res["walks"]), "|", res["verdict"], flush=True)
