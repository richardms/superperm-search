"""A loop that the structure crosses three times (issue 117): finishes that are no trees.

    python experiments/crossed_loops/crossed.py strict IN.jsonl OUT.jsonl CAP SAT_SECONDS [PART NPARTS] [max=N]
    python experiments/crossed_loops/crossed.py wider  IN.jsonl OUT.jsonl CAP SAT_SECONDS [PART NPARTS] [max=N]
    python experiments/crossed_loops/crossed.py twice  IN.jsonl OUT.jsonl CAP SAT_SECONDS [PART NPARTS] [max=N]

IN: lines with "route", "rows", "value" (main paths; the value 2 above a multiple of 5 for a level at n = 7).

Every string we had is a tree: a main path, and whole 2-cycles (loops) that each hang on ONE 1-cycle of what is
there already.  Here one whole 2-cycle Z meets the structure in THREE of its six 1-cycles.  Each of the three is
then walked in two visits, and Z brings three new 1-cycles for three breaks, where three ordinary loops bring
fifteen.  In the units of the notes (length 5908 - T / 5) the total is

    T = K - 12        K the value of the main path, the rest of the finish ordinary loops,

so K = 22 is the 5,906 level, 27 the 5,905 level and 32 the 5,904 level.  The walk is one walk only if the three
1-cycles are met in the same order along the walk as around Z; in the other order it falls into three closed walks.

strict  Z has exactly three 1-cycles on the main path (`crossing_loops`), the other three are new; then the
        ordinary finish problem on the path with Z (`problem`): the first test, the search, the SAT finisher.
        One line per (main path, Z).  A restart skips the loops that have a line, open verdicts too: use another
        output file to try open cases again with other limits.
wider   the three 1-cycles that Z does not bring may also be brought by ordinary loops (`wider_cases`): every
        2-cycle with at most three 1-cycles on the path and every choice of three new ones among the others that
        holds all stranded 1-cycles.  The finish problem is the ordinary one with the three new 1-cycles on the
        structure; a cover that the solver finds is walked, and counts only if the walk is one walk through every
        permutation.  One line per main path (counts) and one per cover found.
twice   two loops that each meet the main path in two 1-cycles and leave it alternately (`interleaved_cases`;
        found by Codex, pull request 119).  Either alone cuts a closed walk off, the two together are one walk.
        The same 12, and eight new 1-cycles in place of three.  One line per main path (counts) and one per
        case that passes the first test.

A restart with the same OUT carries on where the file ends (the restart rules are Codex's, pull request 122).  For
wider and twice a main path whose lines are not all there stops the run: write into a fresh file.
"""
from __future__ import annotations

import itertools
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
for p in (HERE.parents[1], HERE.parent / "chain_parts", HERE.parent / "sat_finish", HERE.parent / "mirror_finish"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import parts                                                  # noqa: E402
from superperm.kernel import tables                           # noqa: E402
from superperm.routes import lay                              # noqa: E402

_THROUGH: dict[int, np.ndarray] = {}


def through(n: int = 7) -> np.ndarray:
    """through[c] = the 2-cycles that hold 1-cycle c"""
    if n not in _THROUGH:
        t = tables(n)
        rows = [[] for _ in range(t.n_cycles)]
        for q, mem in enumerate(t.tc_cycles):
            for c in mem:
                rows[int(c)].append(q)
        _THROUGH[n] = np.array(rows)
    return _THROUGH[n]


def path_walk(kM, n: int = 7) -> np.ndarray:
    """the successor of every permutation when only the laid main path is there"""
    t = tables(n)
    base = t.w1.copy()
    base[kM.exits2] = t.w2[kM.exits2]
    for a, b in kM.joins.items():
        base[a] = b
    return base


def one_walk(kM, base: np.ndarray, loops, new: int, n: int = 7) -> bool:
    """does the path with these whole 2-cycles, which bring `new` 1-cycles, read as one walk from start to end?"""
    t = tables(n)
    nxt = base.copy()
    for q in loops:
        nxt[t.tc_exits[q]] = t.w2[t.tc_exits[q]]
    cur, steps, want = kM.start, 1, n * (len(kM.cycles) + new)
    while cur != kM.end and steps <= want:
        cur = int(nxt[cur])
        steps += 1
    return cur == kM.end and steps == want


def crossing_loops(kM, n: int = 7):
    """-> (the 2-cycles with exactly three 1-cycles on the laid path that give one walk with it, the number of
    2-cycles with exactly three that do not, the path's 1-cycles as flags, its exit permutations)"""
    t = tables(n)
    root = np.zeros(t.n_cycles, bool)
    root[kM.cycles] = True
    ex = parts.exits_of(kM)
    barred = set(int(q) for q in t.tc[np.array(ex)])
    hits = root[t.tc_cycles].sum(axis=1)
    base = path_walk(kM, n)
    good, bad = [], 0
    for q in np.flatnonzero(hits == 3):
        if int(q) in barred:
            continue
        if one_walk(kM, base, [q], t.tc_cycles.shape[1] - 3, n):
            good.append(int(q))
        else:
            bad += 1
    return good, bad, root, ex


def problem(root: np.ndarray, ex, q: int, n: int = 7):
    """the finish problem on the path with the crossed loop q: (loops, their 2-cycles, on), None = first test"""
    t = tables(n)
    on = root.copy()
    on[t.tc_cycles[q]] = True
    rows = t.tc_cycles
    ok = on[rows].sum(axis=1) <= 1
    ok[np.unique(t.tc[np.array(list(ex) + [int(e) for e in t.tc_exits[q]])])] = False
    use = np.flatnonzero(ok)
    cover = np.zeros(t.n_cycles, bool)
    cover[rows[use].ravel()] = True
    if not cover[~on].all() or (t.n_cycles - int(on.sum())) % (n - 2):
        return None
    return rows[use].astype(np.int32), use, on


def strict(text: str, cap: float = 2e5, sat: float = 30.0, n: int = 7, start: int = 0, *, recorded=()) -> list[dict]:
    """one line for every loop that crosses the main path three times in one walk and is not in `recorded` (every
    line also says how many 2-cycles with three 1-cycles on the path do not give one walk)"""
    kM = lay(text, n, start)
    good, bad, root, ex = crossing_loops(kM, n)
    head = dict(route=text, rows=len(kM.rows), value=int(kM.score), T=int(kM.score) - 2 * (n - 1), not_one_walk=bad)
    if not good:
        return [dict(head, result="no crossing loop")]
    lines = []
    for q in good:
        if q in recorded:
            continue
        line = dict(head, crossing_loop=q)
        pr = problem(root, ex, q, n)
        if pr is None:
            line["result"] = "first test"
        else:
            hm, use, on = pr
            res, chosen, tool, steps = parts.decide(hm, on, cap, sat, 1)
            line.update(result=res, tool=tool, steps=int(steps))
            if res == "works":
                loops = sorted(int(use[o]) for o in chosen) + [q]
                w = parts.build(text, [], loops, n, start)
                line.update(loops=loops, length=len(w) if w else None, string=w)
        lines.append(line)
    return lines


def wider_cases(kM, n: int = 7):
    """(Z, its n - 4 new 1-cycles, the path's 1-cycles, barred 2-cycles) for every 2-cycle Z with at most three
    1-cycles on the path whose other 1-cycles hold every stranded 1-cycle"""
    t, thr = tables(n), through(n)
    root = np.zeros(t.n_cycles, bool)
    root[kM.cycles] = True
    ex = np.array(parts.exits_of(kM))
    barred = np.zeros(len(t.tc_cycles), bool)
    barred[t.tc[ex]] = True
    hits = root[t.tc_cycles].sum(axis=1)
    alive = ((hits[thr] <= 1) & ~barred[thr]).any(axis=1)
    S = set(int(c) for c in np.flatnonzero(~root & ~alive))
    for q in np.flatnonzero((hits <= 3) & ~barred):
        off = [int(c) for c in t.tc_cycles[q] if not root[c]]
        if not S <= set(off):
            continue
        for new in itertools.combinations(off, n - 4):
            if S <= set(new):
                yield int(q), new, root, barred


def wider_problem(root: np.ndarray, barred: np.ndarray, q: int, new, n: int = 7):
    t = tables(n)
    on = root.copy()
    on[list(new)] = True
    rows = t.tc_cycles
    ok = (on[rows].sum(axis=1) <= 1) & ~barred
    ok[q] = False
    use = np.flatnonzero(ok)
    cover = np.zeros(t.n_cycles, bool)
    cover[rows[use].ravel()] = True
    if not cover[~on].all() or (t.n_cycles - int(on.sum())) % (n - 2):
        return None
    return rows[use].astype(np.int32), use, on


def wider(text: str, cap: float = 2e5, sat: float = 30.0, n: int = 7, start: int = 0):
    """-> (counts of the outcomes, the lines of the covers found)"""
    kM = lay(text, n, start)
    head = dict(route=text, rows=len(kM.rows), value=int(kM.score), T=int(kM.score) - 2 * (n - 1))
    cnt, lines = {}, []
    for q, new, root, barred in wider_cases(kM, n):
        pr = wider_problem(root, barred, q, new, n)
        if pr is None:
            res = "first test"
        else:
            hm, use, on = pr
            res, chosen, tool, steps = parts.decide(hm, on, cap, sat, 1)
            if res == "works":
                loops = sorted(int(use[o]) for o in chosen) + [q]
                w = parts.build(text, [], loops, n, start)
                res = "works" if w else "cover, not one walk"
                lines.append(dict(head, crossed_loop=q, new=list(new), result=res, loops=loops,
                                  length=len(w) if w else None, string=w))
        cnt[res] = cnt.get(res, 0) + 1
    return cnt, lines


def twice_loops(kM, n: int = 7):
    """-> ([(2-cycle, first and second place along the walk where it leaves the path, its new 1-cycles)] for every
    2-cycle with exactly two 1-cycles on the laid path, the path's 1-cycles as flags, its exits, its walk)"""
    t = tables(n)
    root = np.zeros(t.n_cycles, bool)
    root[kM.cycles] = True
    ex = parts.exits_of(kM)
    barred = set(int(q) for q in t.tc[np.array(ex)])
    base = path_walk(kM, n)
    pos, cur, i = {}, kM.start, 0
    while True:
        pos[cur] = i
        if cur == kM.end:
            break
        cur, i = int(base[cur]), i + 1
    out = []
    for q in np.flatnonzero(root[t.tc_cycles].sum(axis=1) == 2):
        if int(q) in barred:
            continue
        a, b = sorted(pos[int(e)] for e in t.tc_exits[q] if root[t.cyc[e]])
        out.append((int(q), a, b, frozenset(int(c) for c in t.tc_cycles[q] if not root[c])))
    return out, root, ex, base


def interleaved_cases(kM, n: int = 7):
    """(Z1, Z2, problem or None) for every pair of 2-cycles that each meet the path twice, share no new 1-cycle,
    leave the path alternately (Z1, Z2, Z1, Z2 along the walk: each alone cuts a closed walk off, together they
    are one walk) and bring every stranded 1-cycle between them"""
    t, thr = tables(n), through(n)
    loops, root, ex, base = twice_loops(kM, n)
    barred = np.zeros(len(t.tc_cycles), bool)
    barred[t.tc[np.array(ex)]] = True
    hits = root[t.tc_cycles].sum(axis=1)
    alive = ((hits[thr] <= 1) & ~barred[thr]).any(axis=1)
    S = frozenset(int(c) for c in np.flatnonzero(~root & ~alive))
    rows = t.tc_cycles
    for i, (q1, a1, b1, new1) in enumerate(loops):
        for q2, a2, b2, new2 in loops[i + 1:]:
            if not (a1 < a2 < b1 < b2 or a2 < a1 < b2 < b1) or new1 & new2 or not S <= (new1 | new2):
                continue
            on = root.copy()
            on[list(new1 | new2)] = True
            ok = (on[rows].sum(axis=1) <= 1) & ~barred
            ok[[q1, q2]] = False
            use = np.flatnonzero(ok)
            cover = np.zeros(t.n_cycles, bool)
            cover[rows[use].ravel()] = True
            if not cover[~on].all() or (t.n_cycles - int(on.sum())) % (n - 2):
                yield q1, q2, None
            else:
                yield q1, q2, (rows[use].astype(np.int32), use, on)


def interleaved(text: str, cap: float = 2e5, sat: float = 30.0, n: int = 7, start: int = 0):
    """two interleaved loops in place of one crossed three times (the same 12, eight new 1-cycles):
    -> (counts of the outcomes, the lines of the cases that pass the first test)"""
    kM = lay(text, n, start)
    head = dict(route=text, rows=len(kM.rows), value=int(kM.score), T=int(kM.score) - 2 * (n - 1))
    cnt, lines = {}, []
    for q1, q2, pr in interleaved_cases(kM, n):
        if pr is None:
            res = "first test"
        else:
            hm, use, on = pr
            res, chosen, tool, steps = parts.decide(hm, on, cap, sat, 1)
            line = dict(head, loops_met_twice=[q1, q2], result=res, tool=tool, steps=int(steps))
            if res == "works":
                loops = sorted(int(use[o]) for o in chosen) + [q1, q2]
                w = parts.build(text, [], loops, n, start)
                line.update(loops=loops, length=len(w) if w else None, string=w)
                if not w:
                    line["result"] = res = "cover, not one walk"
            lines.append(line)
        cnt[res] = cnt.get(res, 0) + 1
    return cnt, lines


def detail_lines(mode: str, cnt: dict) -> int:
    """the lines that follow the counts line of a main path: wider one per cover found, twice one per case that
    passes the first test"""
    if mode == "wider":
        return cnt.get("works", 0) + cnt.get("cover, not one walk", 0)
    return sum(v for k, v in cnt.items() if k != "first test")


def main(argv):
    mode, inp, outp, cap, sat = argv[1], argv[2], argv[3], float(argv[4]), float(argv[5])
    rest = [a for a in argv[6:] if not a.startswith("max=")]
    most = [int(a[4:]) for a in argv[6:] if a.startswith("max=")]
    part, nparts = (int(rest[0]), int(rest[1])) if rest else (0, 1)
    tot, t0, done = {}, time.time(), set()
    recorded, pending, separator = {}, {}, ""
    try:
        with open(outp) as previous:
            for x in previous:
                row = json.loads(x)
                route = row["route"]
                separator = "" if x.endswith("\n") else "\n"
                if mode == "strict":
                    if row.get("result") == "no crossing loop":
                        done.add(route)
                    else:
                        recorded.setdefault(route, set()).add(row["crossing_loop"])
                elif "counts" in row:
                    pending[route] = detail_lines(mode, row["counts"])
                    done.add(route)
                else:
                    if route not in pending:
                        raise ValueError(f"missing {mode} summary for {route}")
                    pending[route] -= 1
    except FileNotFoundError:
        pass
    for route, missing in pending.items():
        if missing:
            raise ValueError(f"incomplete {mode} output for {route}, rerun into a fresh file")
    for i, x in enumerate(open(inp)):
        r = json.loads(x)
        if i % nparts != part or r["route"] in done or (most and i >= most[0]):
            continue
        if mode == "strict":
            lines = strict(r["route"], cap, sat, recorded=recorded.get(r["route"], ()))
            if not lines:
                continue
            for line in lines:
                tot[line["result"]] = tot.get(line["result"], 0) + 1
                if line["result"] == "works":
                    print("WORKS", line["length"], line["route"], line["crossing_loop"], flush=True)
        else:
            cnt, lines = wider(r["route"], cap, sat) if mode == "wider" else interleaved(r["route"], cap, sat)
            for k, v in cnt.items():
                tot[k] = tot.get(k, 0) + v
            for line in lines:
                if line["result"] == "works":
                    print("WORKS", line["length"], line["route"], line.get("crossed_loop", line.get("loops_met_twice")),
                          flush=True)
            lines = [dict(route=r["route"], rows=r["rows"], value=r["value"], T=r["value"] - 12, counts=cnt)] + lines
        tot["main paths"] = tot.get("main paths", 0) + 1
        with open(outp, "a") as fh:
            if separator:
                fh.write(separator)
                separator = ""
            for line in lines:
                fh.write(json.dumps(line) + "\n")
        done.add(r["route"])
    print("done", dict(sorted(tot.items())), f"{time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main(sys.argv)
