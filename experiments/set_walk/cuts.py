"""Main paths that cut the rows of a partition further, at the cost the lemma of docs/set_walk.md allows at best.

For a partition P of the set into rows let L(P) be the fewest rows, beyond one, that are not followed by a
three-letter join when the rows may be put in any order, whole 2-cycles entered anywhere and rings of rows allowed.
The lemma: a main path that cuts the rows of P into t more pieces costs at least rows(P) + L(P).  Its proof also
says what a main path that costs exactly that much looks like:

    every cut must gain two three-letter joins, one at each of the two new ends, without losing any other:
    L(the cut partition) = L(P) - t, and the same for every part of the cuts.

So these main paths are found level by level (`tight_cuts`): for t = 1, 2, ... every set of cuts with t more rows
and L = L(P) - t (`cut_sets`: one model, the rows that are not pieces of the rows of P switched off).  If a level is
empty, all higher ones are.  For each set of cuts that is kept, `one_path` asks whether its pieces make ONE path
with only three- and four-letter joins and no ring, and lists them.

    python experiments/set_walk/cuts.py ROUTE [COST] [OUT.json]
        the partitions with the fewest rows of the set of ROUTE that allow COST by the lemma (default: the cost of
        ROUTE less one), and every main path of exactly that cost that cuts their rows further
"""
from __future__ import annotations

import collections
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from partitions import links_of  # noqa: E402
from refine import ring_partitions  # noqa: E402
from rewalk import (N, _graph, _row_model, _solve_quietly, cost_of, lay, least_rows, perm_text,  # noqa: E402
                    steps)


def partition_of(route: str, start=0):
    """The rows of a main path as a partition: [(entry, entries of its 1-cycles)]."""
    nxt = _graph()[2]
    k = lay(route, N, start)
    part = []
    for e, row in zip(k.entries, k.rows):
        run, q = [], int(e)
        for _ in row:
            run.append(q)
            q = int(nxt[q])
        part.append((int(e), tuple(run)))
    return part


def rows_of(part):
    """[(states in order, is a whole 2-cycle)] of a partition given as rows (entry, entries of the 1-cycles)."""
    nxt = _graph()[2]
    out = []
    for p, run in part:
        run = tuple(int(q) for q in run)
        out.append((run, len(run) == N - 1 and int(nxt[run[-1]]) == run[0]))
    return out


def pieces(prows, cuts):
    """The pieces of the rows after the cuts, each as its choices [(entry, last state)].

    A cut (r, i) lies before state i of row r (in a whole 2-cycle cyclically, i = 0 between the last and the
    first).  A whole 2-cycle without cuts is one piece with six choices; with cuts it needs two or more.
    """
    by = collections.defaultdict(list)
    for r, i in cuts:
        by[r].append(i)
    out, runs = [], []
    for r, (run, ring) in enumerate(prows):
        at = sorted(by.get(r, ()))
        if ring:
            if not at:
                out.append([(run[i], run[i - 1]) for i in range(len(run))])
                runs.append((run, True))
                continue
            assert len(at) >= 2, "one cut in a whole 2-cycle only fixes where it is entered"
            for a, b in zip(at, at[1:] + [at[0] + len(run)]):
                piece = tuple(run[i % len(run)] for i in range(a, b))
                out.append([(piece[0], piece[-1])])
                runs.append((piece, False))
        else:
            for a, b in zip([0] + at, at + [len(run)]):
                out.append([(run[a], run[b - 1])])
                runs.append((run[a:b], False))
    return out, runs


def extra_rows(prows, cuts) -> int:
    by = collections.Counter(r for r, i in cuts)
    return sum(c - 1 if prows[r][1] else c for r, c in by.items())


def links(prows, cuts) -> int:
    opts, _ = pieces(prows, cuts)
    return links_of(list(range(len(opts))), opts)


def cut_sets(prows, rows_total: int, most: int, seconds: float = 600.0, threads: int = 1, limit: int = 500):
    """(sets of cuts, complete): every way to cut the rows into exactly `rows_total` pieces with L <= `most`.

    One model for all of them: the model of `rewalk.fewest_links` with the rows that are not pieces of these rows
    switched off, and one more constraint for each set of cuts found, until none is left.
    """
    cyc = _graph()[0]
    where = {q: (r, i) for r, (run, ring) in enumerate(prows) for i, q in enumerate(run)}
    S = sorted({int(cyc[q]) for q in where})
    s, rows, y, links_, first, last = _row_model(S, rows_total, False, most, seconds, threads)
    same = collections.defaultdict(list)
    for i, (p, run) in enumerate(rows):
        if all(q in where for q in run):
            same[frozenset(run)].append(i)
        else:
            s.Add(y[i] == 0)
    out = []
    while len(out) < limit:
        r = _solve_quietly(s)
        if r == 2:
            return out, True
        if r != 0:
            return out, False
        chosen = [i for i in range(len(rows)) if y[i].solution_value() > 0.5]
        cuts = set()
        for i in chosen:
            run = rows[i][1]
            row, at = where[run[0]]
            if len(run) < len(prows[row][0]) and (prows[row][1] or at > 0):
                cuts.add((row, at))
        out.append(frozenset(cuts))
        s.Add(sum(y[j] for i in chosen for j in same[frozenset(rows[i][1])]) <= rows_total - 1)
    return out, False


def tight_cuts(part, log=None, seconds: float = 600.0, threads: int = 1):
    """(L(P), {t: [sets of cuts with t more rows that reach the bound]}, complete); t = 0 is the partition itself."""
    prows = rows_of(part)
    base = links(prows, frozenset())
    levels = {0: [frozenset()]}
    for t in range(1, base + 1):
        keep, complete = cut_sets(prows, len(prows) + t, base - t, seconds, threads)
        for cuts in keep:
            assert extra_rows(prows, cuts) == t and links(prows, cuts) == base - t
        if log:
            print(f"  cuts with {t} more rows that reach the bound: {len(keep)}, list complete: {complete}",
                  file=log, flush=True)
        if not complete:
            return base, levels, False
        if not keep:                                   # then no larger set of cuts reaches it either (section 5)
            break
        levels[t] = sorted(keep, key=sorted)
    return base, levels, True


def one_path(prows, cuts, most_four: int, every: bool = False, seconds: float = 300.0, workers: int = 4,
             most: int = 10000):
    """Main paths whose rows are exactly the pieces, with three-letter joins and at most `most_four` four-letter ones.

    Returns (answer, walks): answer "none" (a proof), "walks" (complete list if `every`, else one), or "time".
    Each walk is (start, route) as texts, laid again and checked.
    """
    from ortools.sat.python import cp_model

    cyc, w1i, nxt = _graph()
    opts, runs = pieces(prows, cuts)
    n = len(opts)
    m = cp_model.CpModel()
    o = {(a, i): m.NewBoolVar("") for a in range(n) for i in range(len(opts[a]))}
    entry = collections.defaultdict(list)
    for a in range(n):
        m.AddExactlyOne([o[a, i] for i in range(len(opts[a]))])
        for i, (p, last) in enumerate(opts[a]):
            entry[p].append((a, i))
    arcs, joins, four = [], [], []
    first = [m.NewBoolVar("") for _ in range(n)]
    for a in range(n):
        arcs.append((0, a + 1, first[a]))
        arcs.append((a + 1, 0, m.NewBoolVar("")))
        for i, (p, last) in enumerate(opts[a]):
            x = int(w1i[last])
            for code, extra, tab in steps(False):
                for b, j in entry.get(int(tab[x]), ()):
                    if b == a:
                        continue
                    v = m.NewBoolVar("")
                    m.AddImplication(v, o[a, i])
                    m.AddImplication(v, o[b, j])
                    arcs.append((a + 1, b + 1, v))
                    joins.append((v, a, i, b, j, code))
                    if extra:
                        four.append(v)
    m.AddCircuit(arcs)
    m.Add(sum(four) <= int(most_four))
    S = sorted({int(cyc[q]) for run, ring in runs for q in run})
    found = []

    def read(value):
        nxt_piece = {a: (b, code) for v, a, i, b, j, code in joins if value(v)}
        a = next(a for a in range(n) if value(first[a]))
        choice = {a: next(i for i in range(len(opts[a])) if value(o[a, i])) for a in range(n)}
        start, text = opts[a][choice[a]][0], ""
        for _ in range(n):
            text += str(len(runs[a][0]))
            if a not in nxt_piece:
                break
            a, code = nxt_piece[a]
            text += "" if code == "321" else f"[{code}]"
        k = lay(text, N, start)
        assert k is not None and sorted(k.cycles) == S, "the walk does not visit the set"
        assert len(k.rows) == n and cost_of(text) <= n + most_four
        return perm_text(start), text

    class Keep(cp_model.CpSolverSolutionCallback):
        def OnSolutionCallback(self):
            found.append(read(self.BooleanValue))
            if len(found) >= most:
                self.StopSearch()

    s = cp_model.CpSolver()
    s.parameters.max_time_in_seconds = float(seconds)
    if every:
        s.parameters.enumerate_all_solutions = True
        s.parameters.num_workers = 1
        r = s.Solve(m, Keep())
        if r in (cp_model.OPTIMAL, cp_model.INFEASIBLE) and len(found) < most:
            return ("walks" if found else "none"), sorted(set(found))
        return "time", sorted(set(found))
    s.parameters.num_workers = int(workers)
    r = s.Solve(m)
    if r == cp_model.INFEASIBLE:
        return "none", []
    if r in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return "walks", [read(s.BooleanValue)]
    return "time", []


def walks_at_the_bound(cycles, rows_total: int, cost: int, seconds: float = 600.0, threads: int = 4, log=None,
                       budget: float | None = None, known=()):
    """Every main path of exactly `cost` that cuts the rows of a partition into `rows_total` rows further.

    Complete (a proof) when `cost` is the lemma's bound for those partitions, rows_total + the least L(P), and
    every list in the result says so.  `known`: partitions to begin the list with (see `ring_partitions`).
    """
    t0 = time.time()
    parts, complete = ring_partitions(cycles, rows_total, cost - rows_total, seconds=seconds, threads=threads,
                                      budget=budget, known=known)
    out = {"rows": rows_total, "cost": cost, "partitions": len(parts), "list_complete": complete, "each": []}
    if log:
        print(f"partitions into {rows_total} rows that allow cost {cost}: {len(parts)}, list complete: {complete}, "
              f"{time.time() - t0:.0f} s", file=log, flush=True)
    for part in parts:
        prows = rows_of(part)
        base, levels, whole = tight_cuts(part, log, seconds, threads)
        one = {"links": base, "bound": rows_total + base, "cuts_complete": whole,
               "reach_the_bound": {t: len(v) for t, v in levels.items()}, "walks": [], "answers": []}
        if rows_total + base == cost:
            for t, confs in levels.items():
                for cuts in confs:
                    answer, walks = one_path(prows, cuts, base - t, every=True, seconds=seconds)
                    one["answers"].append([t, sorted(cuts), answer, len(walks)])
                    one["walks"] += [[t, w[0], w[1]] for w in walks]
                    if log:
                        print(f"  {t} more rows, cuts {sorted(cuts)}: {answer}, {len(walks)} walks, "
                              f"{time.time() - t0:.0f} s", file=log, flush=True)
        out["each"].append(one)
    out["seconds"] = round(time.time() - t0, 1)
    return out


if __name__ == "__main__":
    route = sys.argv[1]
    S = sorted(set(lay(route, N, 0).cycles))
    known = cost_of(route)
    want = int(sys.argv[2]) if len(sys.argv) > 2 else known - 1
    base, proved = least_rows(S)
    res = walks_at_the_bound(S, base, want, log=sys.stderr)
    res.update(route=route, size=len(S), known_cost=known, least_rows=base, least_rows_proved=proved)
    text = json.dumps(res)
    if len(sys.argv) > 3:
        Path(sys.argv[3]).write_text(text + "\n")
    print(text if len(text) < 3000 else text[:3000] + " ...")
