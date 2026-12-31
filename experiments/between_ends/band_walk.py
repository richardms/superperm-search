"""A best-first walk up the band of M to a target length, one level of M at a time (issue 303).

    python experiments/between_ends/band_walk.py T W L STRIP CEIL OUT.jsonl SRC@LEN [SRC@LEN ...]

The pool: the working main paths of the SRC files (outputs of `lay_up.py` or of this walk), each of length LEN, each
main path once for each length (`extend.ident`).  Again and again the untried main path with the highest M is laid
anew (ties: the one whose last rows were tried least often, then the shorter, then the route): STRIP rows cut at the
right end of both readings, up to L rows laid back, DELTA = -5 (T - LEN), the joins of three letters; of the main paths
laid only those with M from the top (the highest M of length T in the pool, or of any length while there is none)
+ 5 up to the top + CEIL are decided (`settle` with 10,000 nodes, then the SAT finisher 3 s).  Working main paths
join the pool at length T.  The walk stops when no untried main path has M of at least the top - W.  OUT gets the
working and open rows of each try and a summary line (with the start's route, length and DELTA); a try is a start at
one DELTA, and those with a summary in OUT or in an SRC file count as made, so the walk can stop and go on.  SRC files
are read again before each try.
"""
import collections
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lay_up as LU  # noqa: E402  (puts the repository, sym_chains and sat_finish on the path)
import extend as E  # noqa: E402
from chains import join_codes  # noqa: E402
from satfin import finish  # noqa: E402


def end_key(route):
    """The last 6 rows (with their joins) of both readings: main paths that differ only further in are laid alike,
    so the walk tries the main paths whose ends it has tried least first."""
    return tuple(LU.parse(route)[-6:]), tuple(LU.parse(LU.mirror(route))[-6:])


def works(row):
    return row.get('settle') == 'works' or row.get('sat') == 'works'


def lay_try(route, L, delta, codes, strip, lo, hi):
    """lay_up.lay_start with a ceiling: decide only the main paths laid with lo <= M <= hi."""
    t0 = time.time()
    count = {"extensions": 0}
    tally, rows, outside, byM = {}, [], 0, {}
    for e in LU.candidates([route], L, delta, codes, strip, count):
        m = len(LU.lay(e, 7).cycles)
        if m < lo or m > hi:
            outside += 1
            continue
        byM[m] = byM.get(m, 0) + 1
        r, loops, nodes = LU.settle(e, 7, 0, 10000)
        verdict, row = r, None
        if r == "open":
            f = finish(e, "full", 3, "cadical195")
            verdict = "sat_" + f["result"]
            if f["result"] in ("works", "open"):
                row = dict(route=e, settle=r, sat=f["result"], sat_seconds=f["seconds"])
                if f["result"] == "works":
                    row.update(loops=f["loops"], string=f["string"])
        elif r == "works":
            row = dict(route=e, settle=r, loops=[int(x) for x in loops])
        tally[verdict] = tally.get(verdict, 0) + 1
        if row:
            row.update(M=m, rows=len(LU.parse(e)))
            rows.append(row)
    return rows, dict(summary=tally, extensions=count["extensions"], outside=outside,
                      decided_by_M={str(k): v for k, v in sorted(byM.items())}, seconds=round(time.time() - t0, 1))


def read_pool(srcs, out, T, pool, tried):
    for f, length in srcs + [(out, T)]:
        try:
            lines = open(f).readlines()
        except FileNotFoundError:
            continue
        for x in lines:
            r = json.loads(x)
            if 'summary' in r:
                if 'route' in r:    # a try is one start laid at one change of length (delta)
                    tried.add((E.ident(r['route']), r.get('length', length), r.get('delta')))
            elif 'route' in r and (works(r) or ('settle' not in r and 'M' in r)):
                k = (E.ident(r['route']), length)
                if k not in pool:
                    pool[k] = (r.get('M') or len(LU.lay(r['route'], 7).cycles), length, r['route'])


def main():
    T, W, L, strip, ceil, out = (int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]),
                                 int(sys.argv[5]), sys.argv[6])
    srcs = [(a.rsplit('@', 1)[0], int(a.rsplit('@', 1)[1])) for a in sys.argv[7:]]
    codes = join_codes('all3')
    pool, tried = {}, set()
    ends_tried = collections.Counter()
    for f, length in srcs + [(out, T)]:   # tries made before (by this walk or the ones it goes on from)
        try:
            for x in open(f):
                r = json.loads(x)
                if 'summary' in r and 'route' in r:
                    ends_tried[end_key(r['route'])] += 1
        except FileNotFoundError:
            pass
    with open(out, 'a') as fh:
        while True:
            read_pool(srcs, out, T, pool, tried)
            atT = [m for m, length, _ in pool.values() if length == T]
            top = max(atT) if atT else max(m for m, _, _ in pool.values())
            todo = sorted(((m, length, route) for k, (m, length, route) in pool.items()
                           if (k[0], k[1], -5 * (T - k[1])) not in tried and m >= top - W),
                          key=lambda t: (-t[0], ends_tried[end_key(t[2])], t[1], t[2]))
            if not todo:
                print('no untried main path within', W, 'of the top', top, flush=True)
                break
            m, length, route = todo[0]
            delta = -5 * (T - length)
            rows, summ = lay_try(route, L, delta, codes, strip, top + 5, top + ceil)
            for row in rows:
                fh.write(json.dumps(row) + '\n')
            summ.update(route=route, length=length, from_M=m, lo=top + 5, hi=top + ceil, delta=delta)
            fh.write(json.dumps(summ) + '\n')
            fh.flush()
            tried.add((E.ident(route), length, delta))
            ends_tried[end_key(route)] += 1
            print(m, length, top, summ['extensions'], summ['summary'], 'works', sum(works(r) for r in rows),
                  summ['seconds'], len(todo) - 1, 'left', time.strftime('%H:%M:%S'), flush=True)


if __name__ == '__main__':
    main()
