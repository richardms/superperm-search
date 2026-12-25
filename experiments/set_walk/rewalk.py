"""The best main path through a given set of 1-cycles ("set first, walk second").

A finish (the loops that bring in every 1-cycle off the main path) depends only on WHICH 1-cycles the main path
visits, not on their order or on the joins.  The length is 5908 - value / 5 with

    value = 1-cycles - 5 * cost,      cost = rows + (letters of every join beyond three),

so a main path of lower cost through the same set would turn every known finish of that set into a shorter
string.  Nothing is assumed about the walk: rows of 1 to 6 of any hopping symbol, any joins, any start and end.

Exact tools, each a proof when it says no:

`least_rows(S)`      the fewest rows that partition S (joins not asked for).  No main path through S has fewer.
`search(S, ...)`     every main path through S from every start, depth first, with at most so many rows, so much
                     cost and so many extra letters.  Bound: prices of the 1-cycles from the linear program of
                     the row partition; no row inside S is priced above one row (checked in whole numbers), so
                     the 1-cycles still to visit need at least the sum of their prices in rows.
`fewest_links(S, R)` over all partitions of S into exactly R rows: the fewest rows that are not followed by a
                     three-letter join, minus one.  Whole 2-cycles may be entered at any of their six 1-cycles,
                     rows may be put in any order, and the rows are even allowed to close into rings, so the
                     number is a lower bound of the letters beyond three that the joins of any main path with
                     that partition need (a join of four letters costs 1, longer ones more).

A lemma carries `fewest_links` from a partition to every partition that only cuts its rows further (docs/set_walk.md):
cost(any main path whose rows refine partition P) >= rows(P) + fewest_links(P).

Solvers: CP-SAT, GLOP and HiGHS from OR-tools, which the repository already uses, and numba for the search.

    python experiments/set_walk/rewalk.py ROUTE            # the three tools on the set of one main path
"""
from __future__ import annotations

import collections
import itertools
import sys
import time
from functools import lru_cache
from pathlib import Path

import numba as nb
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from superperm.kernel import tables  # noqa: E402
from superperm.perms import all_perms  # noqa: E402
from superperm.routes import join_table, lay, parse  # noqa: E402

N = 7
D = 1_000_000          # one row, in the whole numbers the prices are kept in


def _codes(w: int) -> list[str]:
    first = "".join(str(i) for i in range(1, w + 1))
    rest = ["".join(p) for p in itertools.permutations(first) if "".join(p) != first]
    return sorted(rest, reverse=True)          # 321, 4321, 54321 first


@lru_cache(maxsize=None)
def steps(five: bool = False):
    """(code, extra, table) of every join: extra is what it costs beyond the row it starts."""
    out = [(c, 0, np.asarray(join_table(N, c))) for c in _codes(3)]
    out += [(c, 1, np.asarray(join_table(N, c))) for c in _codes(4)]
    if five:
        out += [(c, 2, np.asarray(join_table(N, c))) for c in _codes(5)]
    return out


@lru_cache(maxsize=None)
def _graph():
    t = tables(N)
    cyc, w1i, w2 = np.asarray(t.cyc), np.asarray(t.w1_inv), np.asarray(t.w2)
    return cyc, w1i, w2[w1i]                   # 1-cycle of a permutation, its exit, the entry of the next in its row


def cost_of(text: str) -> int:
    """Rows plus the letters of the joins beyond three."""
    rows = parse(text)
    return len(rows) + sum(len(j) - 3 for d, j in rows if j)


def budget_for(size: int, value: int) -> int:
    """The cost a main path through `size` 1-cycles may have to reach `value`."""
    return (size - value) // 5


def perm_text(p: int) -> str:
    return "".join(str(int(x) + 1) for x in all_perms(N)[p])


def rows_in(cycles):
    """Every row that lies inside the set: (entry permutation, entries of its 1-cycles in order).

    A whole 2-cycle inside the set comes six times as a row of 6, once for each 1-cycle it can be entered at.
    """
    cyc, _, nxt = _graph()
    ins, out = {int(c) for c in cycles}, []
    for p in range(len(cyc)):
        if int(cyc[p]) not in ins:
            continue
        q, run, seen = p, [], set()
        for _ in range(N - 1):
            c = int(cyc[q])
            if c not in ins or c in seen:
                break
            seen.add(c)
            run.append(q)
            out.append((p, tuple(run)))
            q = int(nxt[q])
    return out


def blocks_in(cycles):
    """The rows as sets of 1-cycles (a whole 2-cycle once)."""
    cyc, _, _ = _graph()
    out = {}
    for p, run in rows_in(cycles):
        out.setdefault(frozenset(int(cyc[q]) for q in run), None)
    return list(out)


def least_rows(cycles, seconds: float = 120.0, workers: int = 4):
    """(rows, proved): the fewest rows that partition the set.  A lower bound for the rows of every main path."""
    from ortools.sat.python import cp_model

    S = sorted({int(c) for c in cycles})
    blocks = blocks_in(S)
    m = cp_model.CpModel()
    y = [m.NewBoolVar("") for _ in blocks]
    cover = collections.defaultdict(list)
    for i, b in enumerate(blocks):
        for c in b:
            cover[c].append(y[i])
    for c in S:
        m.AddExactlyOne(cover[c])
    m.Minimize(sum(y))
    s = cp_model.CpSolver()
    s.parameters.max_time_in_seconds = float(seconds)
    s.parameters.num_workers = int(workers)
    r = s.Solve(m)
    if r == cp_model.OPTIMAL:
        return int(round(s.ObjectiveValue())), True
    return int(np.ceil(s.BestObjectiveBound() - 1e-6)), False


def prices(cycles):
    """({1-cycle: price}, value of the linear program).  Whole numbers, D = one row; no row inside the set is
    priced above D (asserted), so any part of the set needs at least ceil(sum of its prices / D) rows."""
    from ortools.linear_solver import pywraplp

    S = sorted({int(c) for c in cycles})
    blocks = blocks_in(S)
    s = pywraplp.Solver.CreateSolver("GLOP")
    u = {c: s.NumVar(0, 1, "") for c in S}
    for b in blocks:
        s.Add(sum(u[c] for c in b) <= 1)
    s.Maximize(sum(u.values()))
    s.Solve()
    best = s.Objective().Value()
    t = s.NumVar(0, 1, "")                     # among the best prices, the most even ones
    for c in S:
        s.Add(u[c] >= t)
    s.Add(sum(u.values()) >= best - 1e-9)
    s.Maximize(t)
    s.Solve()
    U = {c: max(0, int(u[c].solution_value() * D * (1 - 1e-7))) for c in S}
    assert max(sum(U[c] for c in b) for b in blocks) <= D, "a row is priced above one row"
    return U, best


@nb.njit(cache=True)
def _dfs(start, max_cost, max_rows, max_extra, D, U, ins, okp, cy, wi, nx, J, ex, total, size, node_cap, seen,
         out_rows):
    """Every main path from one start.  Returns (walks found or -1 if out of steps, steps).

    A 1-cycle may be entered only at a permutation with okp set (all of them, or the states of one partition).

    The first out_rows.shape[0] of them are written to out_rows[w] as rows of (entry, 1-cycles, join or -1).
    """
    NJ = J.shape[0]
    MAXR = out_rows.shape[1]
    ent = np.zeros(MAXR, np.int64)
    cur = np.zeros(MAXR, np.int64)
    ln = np.zeros(MAXR, np.int64)
    jx = np.zeros(MAXR, np.int64)
    eb = np.zeros(MAXR, np.int64)              # extra letters before this row
    lastp = np.zeros(MAXR, np.int64)
    ju = np.zeros(MAXR, np.int64)
    rc = np.zeros((MAXR, 6), np.int64)
    depth = 0
    ent[0] = start
    cur[0] = start
    jx[0] = NJ
    rem = total
    left = size
    nodes = 1
    found = 0
    while depth >= 0:
        k = depth
        if jx[k] >= NJ:                        # make the row one 1-cycle longer, or give it up
            ok = ln[k] < 6
            if ok:
                c = cy[cur[k]]
                ok = ins[c] and not seen[c] and okp[cur[k]]
            if not ok:
                for i in range(ln[k]):
                    c = rc[k, i]
                    seen[c] = False
                    rem += U[c]
                    left += 1
                ln[k] = 0
                depth -= 1
                continue
            seen[c] = True
            rc[k, ln[k]] = c
            ln[k] += 1
            rem -= U[c]
            left -= 1
            lastp[k] = cur[k]
            cur[k] = nx[cur[k]]
            rows = k + 1
            if left == 0:
                if rows <= max_rows and rows + eb[k] <= max_cost:
                    if found < out_rows.shape[0]:
                        for i in range(k + 1):
                            out_rows[found, i, 0] = ent[i]
                            out_rows[found, i, 1] = ln[i]
                            out_rows[found, i, 2] = ju[i] if i < k else -1
                        out_rows[found, k + 1, 0] = -1
                    found += 1
                jx[k] = NJ
                continue
            need = (rem + D - 1) // D
            jx[k] = 0 if rows + need <= max_rows and rows + need + eb[k] <= max_cost else NJ
            continue
        j = jx[k]                              # the next join from the end of the row as it stands
        jx[k] += 1
        e = eb[k] + ex[j]
        if e > max_extra or (k + 1) + (rem + D - 1) // D + e > max_cost:
            continue
        e2 = J[j, wi[lastp[k]]]
        c2 = cy[e2]
        if ins[c2] and not seen[c2] and okp[e2] and k + 2 < MAXR:
            nodes += 1
            if nodes > node_cap:
                return -1, nodes
            ju[k] = j
            depth += 1
            ent[depth] = e2
            cur[depth] = e2
            ln[depth] = 0
            jx[depth] = NJ
            eb[depth] = e
    return found, nodes


def _job(args):
    S, U, starts, max_cost, max_rows, max_extra, five, cap, keep, states = args
    cyc, w1i, nxt = _graph()
    ins = np.zeros(len(set(int(c) for c in cyc)), np.bool_)
    ins[list(S)] = True
    Ua = np.zeros(len(ins), np.int64)
    for c in S:
        Ua[c] = U[c]
    st = steps(five)
    J = np.array([tab for code, extra, tab in st], np.int64)
    ex = np.array([extra for code, extra, tab in st], np.int64)
    codes = [code for code, extra, tab in st]
    cy, wi, nx = cyc.astype(np.int64), w1i.astype(np.int64), nxt.astype(np.int64)
    okp = np.ones(len(cyc), np.bool_)
    if states is not None:
        okp[:] = False
        okp[list(states)] = True
    out = []
    for p in starts:
        seen = np.zeros(len(ins), np.bool_)
        rows = np.full((keep, len(S) + 3, 3), -1, np.int64)
        found, nodes = _dfs(p, max_cost, max_rows, max_extra, D, Ua, ins, okp, cy, wi, nx, J, ex, int(Ua.sum()),
                            len(S), cap, seen, rows)
        walks = []
        for w in range(min(max(int(found), 0), keep)):
            text, i = "", 0
            while rows[w, i, 0] >= 0:
                j = rows[w, i, 2]
                text += f"{rows[w, i, 1]}" + ("" if j < 0 or codes[j] == "321" else f"[{codes[j]}]")
                i += 1
            walks.append((int(rows[w, 0, 0]), text))
        out.append((int(p), int(found), int(nodes), walks))
    return out


def search(cycles, max_cost: int, max_rows: int | None = None, max_extra: int | None = None, five: bool = True,
           cap: int = 10**9, procs: int = 4, starts=None, U=None, keep: int = 1, states=None):
    """Every main path through exactly `cycles`, from every start, within the three limits.

    With `states` (entry permutations, one for each 1-cycle: the states of a partition) only the main paths that
    enter every 1-cycle at its state are walked: those that cut the rows of that partition further.

    Returns a dict: walks (the first `keep` of every start that has any, each laid again and checked), found (how
    many in all), out_of_steps (starts that hit `cap`; the answer is a proof only if this is empty), steps, starts.
    Joins of six letters and more are not walked; they cost 3 and more.
    """
    from multiprocessing import Pool

    cyc, _, _ = _graph()
    S = sorted({int(c) for c in cycles})
    if U is None:
        U, _ = prices(S)
    max_rows = max_cost if max_rows is None else max_rows
    max_extra = max_cost if max_extra is None else max_extra
    if states is not None:
        states = sorted({int(p) for p in states})
        assert sorted(int(cyc[p]) for p in states) == S, "one state for each 1-cycle of the set"
    perms = (states if states is not None else [p for p in range(len(cyc)) if int(cyc[p]) in set(S)]) \
        if starts is None else list(starts)
    n = max(1, min(len(perms), procs * 16))
    jobs = [(S, U, perms[i::n], max_cost, max_rows, max_extra, five, cap, max(1, int(keep)), states)
            for i in range(n)]
    if procs > 1:
        with Pool(procs) as pool:
            res = [r for part in pool.imap_unordered(_job, jobs) for r in part]
    else:
        res = [r for job in jobs for r in _job(job)]
    walks = []
    for p, found, nodes, some in res:
        for start, text in some:
            k = lay(text, N, start)
            assert k is not None and set(k.cycles) == set(S), "the walk does not visit the set"
            assert cost_of(text) <= max_cost, "the walk costs more than asked"
            walks.append((perm_text(start), text))
    return {"size": len(S), "max_cost": max_cost, "max_rows": max_rows, "max_extra": max_extra, "five": five,
            "starts": len(res), "out_of_steps": sorted(p for p, f, n, w in res if f < 0),
            "steps": sum(n for p, f, n, w in res), "found": sum(max(f, 0) for p, f, n, w in res), "walks": sorted(walks)}


def _row_model(cycles, rows_total: int, reduced: bool, most, seconds: float, threads: int):
    from ortools.linear_solver import pywraplp

    cyc, w1i, nxt = _graph()
    S = sorted({int(c) for c in cycles})
    rows = rows_in(S)
    s = pywraplp.Solver.CreateSolver("HIGHS")
    y = [s.BoolVar("") for _ in rows]
    cover = collections.defaultdict(list)
    begins, ends = collections.defaultdict(list), collections.defaultdict(list)
    begins5, ends5 = collections.defaultdict(list), collections.defaultdict(list)
    for i, (p, run) in enumerate(rows):
        begins[p].append(y[i])
        ends[run[-1]].append(y[i])
        if len(run) < N - 1:
            begins5[p].append(y[i])
            ends5[run[-1]].append(y[i])
        for q in run:
            cover[int(cyc[q])].append(y[i])
    for c in S:
        s.Add(sum(cover[c]) == 1)
    s.Add(sum(y) == int(rows_total))
    if reduced:                                # no row may end where the next row of the same 2-cycle begins
        for a in list(ends5):
            b = int(nxt[a])
            if b in begins5:
                s.Add(sum(ends5[a]) + sum(begins5[b]) <= 1)
    out, into, links = collections.defaultdict(list), collections.defaultdict(list), []
    for p in list(ends):
        x = int(w1i[p])
        for code, extra, tab in steps(False):
            if extra:
                continue
            q = int(tab[x])
            if q in begins and cyc[q] != cyc[p]:
                v = s.BoolVar("")
                out[p].append(v)
                into[q].append(v)
                links.append((v, p, q, code))
    last = {p: s.BoolVar("") for p in ends}
    first = {p: s.BoolVar("") for p in begins}
    for p in ends:
        s.Add(sum(out[p]) + last[p] == sum(ends[p]))
    for p in begins:
        s.Add(sum(into[p]) + first[p] == sum(begins[p]))
    s.Add(sum(last.values()) >= 1)             # a main path has a last row
    other = sum(last.values()) - 1
    if most is not None:
        s.Add(other <= int(most))
    s.Minimize(other)
    s.SetTimeLimit(int(seconds * 1000))
    s.SetNumThreads(int(threads))
    return s, rows, y, links, first, last


def _solve_quietly(s):
    import os

    sys.stdout.flush()
    devnull, saved = os.open(os.devnull, os.O_WRONLY), os.dup(1)
    os.dup2(devnull, 1)                         # the solver prints a banner
    try:
        return s.Solve()
    finally:
        os.dup2(saved, 1)
        os.close(devnull)
        os.close(saved)


def fewest_links(cycles, rows_total: int, reduced: bool = False, most: int | None = None, seconds: float = 600.0,
                 threads: int = 4):
    """Over all partitions of the set into exactly `rows_total` rows: the fewest links that are not three-letter joins.

    A link is what follows a row; the last row has none.  Rings of rows are allowed, so the number is a lower
    bound.  reduced=True leaves out partitions in which two rows could be merged into one (they are covered by the
    partition with the rows merged, by the lemma).  most=m only asks whether m such links are enough.
    Returns a dict with status ("optimal", "infeasible", ...), links, bound.
    """
    t0 = time.time()
    s, rows, y, links, first, last = _row_model(cycles, rows_total, reduced, most, seconds, threads)
    r = _solve_quietly(s)
    status = {0: "optimal", 1: "feasible", 2: "infeasible"}.get(r, "not solved")
    return {"status": status, "links": int(round(s.Objective().Value())) if r in (0, 1) else None,
            "bound": float(np.ceil(s.Objective().BestBound() - 1e-6)) if r in (0, 1) else None,
            "rows_total": int(rows_total), "reduced": reduced, "most": most, "rows_listed": len(rows),
            "three_letter_links_listed": len(links), "seconds": round(time.time() - t0, 1)}


def shortest_join(x: int, e: int):
    """The shortest join from exit permutation x to entry permutation e: (code, letters), None if seven letters are needed."""
    px, pe = [int(v) for v in all_perms(N)[x]], [int(v) for v in all_perms(N)[e]]
    for w in range(3, N):
        if px[w:] == pe[:N - w]:
            return "".join(str(px.index(v) + 1) for v in pe[N - w:]), w
    return None


def walk_on_rows(cycles, rows_total: int, seconds: float = 600.0, threads: int = 4, rounds: int = 200):
    """The cheapest main path over all partitions into exactly `rows_total` rows, rings forbidden one at a time.

    Returns (answer, walk, facts): answer "walk" with walk = (start permutation as text, route), laid again and
    checked; "links" if the pieces cannot be put in a row with joins of at most six letters (then only
    facts["links"] is given); "time" if the rounds or the seconds ran out.  The walk has the fewest links that are
    not three-letter joins; its pieces are put in the order that costs the fewest letters.  facts["links"] is that
    fewest number, exact for this number of rows (no rings), not only a bound.
    """
    cyc, w1i, nxt = _graph()
    t0 = time.time()
    s, rows, y, links, first, last = _row_model(cycles, rows_total, False, None, seconds, threads)
    facts = {"rows_total": int(rows_total), "rounds": 0, "rings_cut": 0}
    while facts["rounds"] < rounds and time.time() - t0 < seconds:
        facts["rounds"] += 1
        r = _solve_quietly(s)
        if r != 0:
            break
        by_entry = {p: run for i, (p, run) in enumerate(rows) if y[i].solution_value() > 0.5}
        after = {p: (q, code, v) for v, p, q, code in links if v.solution_value() > 0.5}
        pieces, seen = [], set()
        for p0 in [p for p, v in first.items() if v.solution_value() > 0.5]:
            p, text = p0, ""
            while True:
                run = by_entry[p]
                seen.add(p)
                if run[-1] not in after:
                    pieces.append((p0, text + f"{len(run)}", int(w1i[run[-1]])))
                    break
                p, code, _ = after[run[-1]]
                text += f"{len(run)}" if code == "321" else f"{len(run)}[{code}]"
        rings = 0
        for p0 in by_entry:
            if p0 in seen:
                continue
            ring, p = [], p0
            while p not in seen:
                seen.add(p)
                p, code, v = after[by_entry[p][-1]]
                ring.append(v)
            s.Add(sum(ring) <= len(ring) - 1)
            rings += 1
        facts["rings_cut"] += rings
        if rings:
            continue
        facts["links"] = len(pieces) - 1
        best = None                              # the order of the pieces that costs the fewest letters
        for order in itertools.permutations(range(len(pieces))) if len(pieces) <= 8 else [tuple(range(len(pieces)))]:
            text, extra, ok = "", 0, True
            for a, b in zip(order, order[1:]):
                j = shortest_join(pieces[a][2], pieces[b][0])
                if j is None:
                    ok = False
                    break
                text += pieces[a][1] + f"[{j[0]}]"
                extra += j[1] - 3
            if ok and (best is None or extra < best[0]):
                best = (extra, pieces[order[0]][0], text + pieces[order[-1]][1])
        facts["seconds"] = round(time.time() - t0, 1)
        if best is None:                         # some piece can only be reached by writing a whole permutation
            return "links", None, facts
        k = lay(best[2], N, best[1])
        assert k is not None and set(k.cycles) == {int(c) for c in cycles}, "the walk does not visit the set"
        facts.update(cost=cost_of(best[2]), value=int(k.score), rows=len(k.rows), extra_letters=best[0])
        return "walk", (perm_text(best[1]), best[2]), facts
    facts["seconds"] = round(time.time() - t0, 1)
    return "time", None, facts


if __name__ == "__main__":
    route = sys.argv[1]
    k = lay(route, N, 0)
    S, known = sorted(set(k.cycles)), cost_of(route)
    print(f"{route}\n  {len(S)} 1-cycles, {len(k.rows)} rows, cost {known}, value {k.score}")
    base, proved = least_rows(S)
    print(f"  fewest rows of any partition: {base}{'' if proved else ' (not proved)'}")
    if base == known:
        print("  the main path has as many rows as any partition needs and no join beyond three letters: no better walk")
    elif len(S) <= 150:
        res = search(S, known - 1)
        print(f"  every main path of cost {known - 1} or less, all starts: found {res['found']}, steps {res['steps']:,}, "
              f"out of steps {len(res['out_of_steps'])}", res["walks"][:3])
    else:
        res = fewest_links(S, base)
        print(f"  with {base} rows: at least {res['links']} links are not three-letter joins ({res['status']}, "
              f"{res['seconds']} s), so cost {base + (res['links'] or 0)} at least; known {known}")
