"""The idea of docs/set_walk.md turned round: make the set larger by walking loops of a known finish as rows.

    python experiments/set_walk/loops_as_rows.py [OUT.json]

A loop of a finish hangs on one 1-cycle; its other five can be walked as a row of five.  If such rows, joined to
each other by three-letter joins, connect the end of one stretch of the main path to the beginning of another (the
stretches are what lies between the joins of four letters and more), they can stand in place of a long join: k loops
cost k rows and save at least one letter while bringing 5k 1-cycles, so the value goes up by 5 or more.  The loops
left over are still a finish if every loop taken hangs on the main path or on another loop taken.

Reads every (main path, finish) on file and counts, for each: three-letter joins from the end of a stretch to the
beginning of a loop row, from the end of a loop row to the beginning of a stretch, and chains of up to five loop
rows between two stretches.
"""
from __future__ import annotations

import collections
import glob
import json
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

from rewalk import N, _graph, steps  # noqa: E402
from run_sets import _open  # noqa: E402
from superperm.kernel import tables  # noqa: E402
from superperm.routes import lay, parse  # noqa: E402


def loop_rows(on_path, loops):
    """{loop: (1-cycle it hangs on, its other five 1-cycles as a row of states, the loop it hangs on or None)},
    or None if the loops do not hang on the main path as a tree."""
    t = tables(N)
    cyc, _, nxt = _graph()
    w1, exits = np.asarray(t.w1), np.asarray(t.tc_exits)
    brought = {c: None for c in on_path}
    todo, out = list(loops), {}
    while todo:
        rest = []
        for q in todo:
            states = [int(w1[x]) for x in exits[q]]
            inside = [p for p in states if int(cyc[p]) in brought]
            if len(inside) != 1:
                rest.append(q)
                continue
            row, p = [], int(nxt[inside[0]])
            while p != inside[0]:
                row.append(p)
                p = int(nxt[p])
            out[q] = (int(cyc[inside[0]]), row, brought[int(cyc[inside[0]])])
            for p in row:
                brought[int(cyc[p])] = q
        if len(rest) == len(todo):
            return None
        todo = rest
    return out


def stretches(route: str, start=0):
    """(laid main path, [(first entry, last exit) of each stretch], letters of the joins between them)."""
    _, w1i, nxt = _graph()
    k = lay(route, N, start)
    if k is None:
        return None
    out, letters, first, x = [], [], k.entries[0], None
    for i, ((d, j), e) in enumerate(zip(parse(route), k.entries)):
        q = e
        for _ in range(d - 1):
            q = int(nxt[q])
        x = int(w1i[q])
        if j and len(j) > 3:
            out.append((first, x))
            letters.append(len(j))
            first = k.entries[i + 1]
    out.append((first, x))
    return k, out, letters


def chains(route: str, loops, start=0, longest: int = 5):
    """(counts, chains) for one main path and one finish; a chain is (from stretch, to stretch, loops, whether the
    loops left over are still a finish)."""
    _, w1i, _ = _graph()
    three = [tab for code, extra, tab in steps(False) if extra == 0]
    k, parts, letters = stretches(route, start)
    rows = loop_rows(set(k.cycles), loops)
    if rows is None or 5 * len(rows) + len(k.cycles) != 720:
        return None
    after = lambda x: [int(tab[x]) for tab in three]                        # noqa: E731
    begins = {row[0]: q for q, (c, row, parent) in rows.items()}
    reach = collections.defaultdict(list)
    onward = {}
    for q, (c, row, parent) in rows.items():
        to = after(int(w1i[row[-1]]))
        onward[q] = [begins[p] for p in to if p in begins]
        for p in to:
            reach[p].append(q)
    counts, found = collections.Counter(), []
    counts["end of a loop row to the beginning of a stretch"] = sum(len(reach.get(s, ())) for s, x in parts)
    for i, (s_i, x_i) in enumerate(parts):
        first = [begins[p] for p in after(x_i) if p in begins]
        counts["end of a stretch to the beginning of a loop row"] += len(first)
        for j, (s_j, x_j) in enumerate(parts):
            last = set(reach.get(s_j, ()))
            if i == j or not first or not last:
                continue
            stack = [[q] for q in first]
            while stack:
                path = stack.pop()
                if path[-1] in last:
                    found.append((i, j, path, all(rows[q][2] is None or rows[q][2] in path for q in path)))
                if len(path) < longest:
                    stack += [path + [q] for q in onward[path[-1]] if q not in path]
    return counts, found


if __name__ == "__main__":
    total, by_value, found, seen = collections.Counter(), collections.Counter(), [], set()
    for f in sorted(glob.glob(str(ROOT / "data" / "*" / "*.jsonl*"))):
        if "set_walk" in f or "route_training_set" in f:
            continue
        with _open(f) as fh:
            for line in fh:
                r = json.loads(line)
                if not isinstance(r.get("route"), str):
                    break
                fins = r.get("finishes") if isinstance(r.get("finishes"), list) else \
                    [r["loops"]] if isinstance(r.get("loops"), list) else []
                fins = [x for x in fins if isinstance(x, list) and x and isinstance(x[0], int)]
                start = r.get("start", 0)
                if not fins or not any(len(j) > 3 for d, j in parse(r["route"]) if j):
                    continue
                for loops in fins:
                    key = (r["route"], str(start), tuple(sorted(loops)))
                    if key in seen:
                        continue
                    seen.add(key)
                    res = chains(r["route"], loops, start)
                    if res is None:
                        total["not a finish as stored"] += 1
                        continue
                    total["finishes"] += 1
                    by_value[lay(r["route"], N, start).score] += 1
                    total.update(res[0])
                    total["chains"] += len(res[1])
                    found += [{"route": r["route"], "start": start, "loops": sorted(loops), "from": i, "to": j,
                               "chain": path, "finish_left": ok, "file": os.path.relpath(f, ROOT)}
                              for i, j, path, ok in res[1]][:100]
    out = {"counts": dict(total), "finishes_by_value_of_the_main_path": dict(sorted(by_value.items())),
           "chains_found": found}
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k != "chains_found"}), "chains:", len(found))
