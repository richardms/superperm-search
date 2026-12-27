"""Forests that leave at most K of a main path's off-path 1-cycles uncovered (a near miss), listed with a SAT
solver, and for each one the loop-first search for main paths through exactly what it leaves.

    python experiments/loop_first/near_forest.py ROUTE K COUNT OUT.jsonl [SECONDS 600] [ENDS 1000] [TAIL 1000]
        [JOINS 321,4321] [ROWS 643] [CAP 2e9]

The model is the SAT finisher's (experiments/sat_finish/satfin.py) with one more variable per off-path 1-cycle,
"left uncovered": every off-path 1-cycle is brought in by exactly one option or left, at most K are left, and
nothing hangs from a left 1-cycle.  Rings are cut as there (a cut may also be met by leaving a member of the
ring).  Each forest found is barred as a set of loops, so the list holds different loop sets.  Needs PySAT.
The solver runs in chunks of conflicts, so the time limit holds inside a hard call too.  The list is the whole
list only when its status is "complete": the solver proved that no other forest exists.  "count" means COUNT
forests came first and "time" that the time ran out; both may leave forests out.  The CLI prints the status
and writes it into every line as `listing`.
Two forests with the same 1-cycles outside their loops and the same groups give the same search: the second is
written with `same_as` and not searched again.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for sub in ("", "experiments/sat_finish", "experiments/never_hop", "experiments/loop_first"):
    sys.path.insert(0, str(ROOT / sub))
from pysat.card import CardEnc, EncType  # noqa: E402
from pysat.solvers import Solver  # noqa: E402
from satfin import options, rings  # noqa: E402
from through import groups_of, join_codes, search  # noqa: E402
from whole import problem  # noqa: E402


def near_forests(text, k, count, seconds=600.0, chunk=50_000):
    """-> (list of dict(loops, left), seconds, status): up to COUNT forests, each leaving at most K 1-cycles.
    status: "complete" (no other forest exists), "count" (stopped at COUNT) or "time" (stopped at SECONDS)."""
    use, hm, on = problem(text)
    hang, brings, who = options(hm, on)
    no = len(on)
    off = [c for c in range(no) if not on[c]]
    nopt = len(hang)
    lists = [[] for _ in range(no)]
    for o, row in enumerate(brings):
        for c in row:
            lists[c].append(o)
    skip = {c: nopt + 1 + i for i, c in enumerate(off)}          # skip[c]: c stays uncovered
    nloop = len(use)
    lv = [nopt + len(off) + 1 + q for q in range(nloop)]        # lv[q]: loop q of hm is used
    top = nopt + len(off) + nloop
    cls = []
    for c in off:
        lits = [o + 1 for o in lists[c]] + [skip[c]]
        cls.append(lits)
        for i, a in enumerate(lits):
            for b in lits[i + 1:]:
                cls.append([-a, -b])
    inside = [set(b) for b in brings]
    for o in range(nopt):
        if not on[hang[o]]:
            cls.append([-(o + 1), -skip[hang[o]]])               # nothing hangs from an uncovered 1-cycle
            for o2 in lists[hang[o]]:
                if o2 > o and hang[o2] in inside[o]:
                    cls.append([-(o + 1), -(o2 + 1)])
    by_loop = [[] for _ in range(nloop)]
    for o in range(nopt):
        by_loop[who[o]].append(o + 1)
        cls.append([-(o + 1), lv[who[o]]])
    for q in range(nloop):
        cls.append([-lv[q]] + by_loop[q])
    card = CardEnc.atmost(lits=[skip[c] for c in off], bound=k, top_id=top, encoding=EncType.seqcounter)
    s = Solver(name='cadical195', bootstrap_with=cls + card.clauses)
    t0, out, status = time.time(), [], None
    onx = on.copy()
    try:
        while status is None:
            if len(out) >= count:
                status = "count"
                break
            r = None
            while r is None and time.time() - t0 < seconds:
                s.conf_budget(chunk)
                r = s.solve_limited()                            # None: the chunk ran out, not an answer
            if r is None:
                status = "time"
            elif r is False:
                status = "complete"
            if status is not None:
                break
            m = s.get_model()
            chosen = [v - 1 for v in m[:nopt] if v > 0]
            left = [c for c in off if m[skip[c] - 1] > 0]
            onx[:] = on
            onx[left] = True                                     # uncovered 1-cycles are leaves: no ring through them
            cut = rings(chosen, hang, brings, onx)
            if cut:
                for U in cut:
                    ins = set(U)
                    s.add_clause(sorted({o + 1 for c in U for o in lists[c] if hang[o] not in ins}
                                        | {skip[c] for c in U}))
                continue
            loops = sorted({int(use[who[o]]) for o in chosen})
            out.append(dict(loops=loops, left=left))
            # Block this exact loop set, not its supersets. With at most K uncovered
            # classes, a larger forest may also be feasible.
            selected = {who[o] for o in chosen}
            s.add_clause([-v if q in selected else v for q, v in enumerate(lv)])
    finally:
        s.delete()
    return out, round(time.time() - t0, 1), status


if __name__ == '__main__':
    text, k, count, outp = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    seconds = float(sys.argv[5]) if len(sys.argv) > 5 else 600.0
    ends = int(sys.argv[6]) if len(sys.argv) > 6 else 1000
    tail = int(sys.argv[7]) if len(sys.argv) > 7 else 1000
    joins = join_codes(sys.argv[8] if len(sys.argv) > 8 else '321,4321')
    rows = [int(c) for c in (sys.argv[9] if len(sys.argv) > 9 else '643')]
    cap = float(sys.argv[10]) if len(sys.argv) > 10 else 2e9
    forests, secs, status = near_forests(text, k, count, seconds)
    print(len(forests), 'forests in', secs, 's, listing', status, flush=True)
    first = {}                     # the search sees only the 1-cycles outside the loops and the groups
    with open(outp, 'w') as fh:
        if not forests:
            # Without forests no line would be written: write one, so that a list proved empty
            # ("complete") can be told from one cut short ("time"). Thanks to Codex, #179.
            fh.write(json.dumps(dict(route=text, listing=status, forests=0,
                                     left_at_most=k, listing_seconds=secs)) + '\n')
        for i, f in enumerate(forests):
            comp, _ = groups_of(f['loops'])
            if first.setdefault(comp.tobytes(), i) != i:
                fh.write(json.dumps(dict(route=text, forest=i, left=f['left'], loops=f['loops'], listing=status,
                                         same_as=first[comp.tobytes()])) + '\n')
                continue
            t0 = time.time()
            res = search(f['loops'], joins, rows, 15, cap, ends=ends, tail=tail)
            line = dict(route=text, forest=i, left=f['left'], loops=f['loops'], listing=status,
                        seconds=round(time.time() - t0, 1), **res)
            fh.write(json.dumps(line) + '\n')
            fh.flush()
            print(i, res['groups'], res['target'], res['steps'], res['capped'],
                  [(fd['route'] == text, fd['value'], fd['length']) for fd in res['found']][:8], len(res['found']),
                  flush=True)
