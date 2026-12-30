"""A best-first walk down the band of M to a target length, one level of M at a time (issue 308): `band_walk.py`
(issue 303) turned over, for the Pantone side.

    python experiments/between_ends/walk_down.py T W L STRIP CEIL OUT.jsonl SRC@LEN [SRC@LEN ...]

The pool: the working main paths of the SRC files (outputs of `lay_down.py` or of this walk), each of length LEN, each
main path once for each length (`extend.ident`).  Again and again the untried main path with the lowest M is laid
anew (ties: the one whose last rows were tried least often, then the shorter, then the route): STRIP rows cut at the
right end of both readings, up to L rows laid back, DELTA = -5 (T - LEN), the joins of three letters; of the main paths
laid only those with M from the bottom (the lowest M of length T in the pool, or of any length while there is none)
- CEIL up to the bottom - 5 are decided (`settle` with 10,000 nodes, then the SAT finisher 3 s).  Working main paths
join the pool at length T.  The walk stops when no untried main path has M of at most the bottom + W.  OUT gets the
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
import band_walk as BW  # noqa: E402  (puts the repository, sym_chains and sat_finish on the path)
from band_walk import E, end_key, join_codes, lay_try, read_pool, works  # noqa: E402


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
            bottom = min(atT) if atT else min(m for m, _, _ in pool.values())
            todo = sorted(((m, length, route) for k, (m, length, route) in pool.items()
                           if (k[0], k[1], -5 * (T - k[1])) not in tried and m <= bottom + W),
                          key=lambda t: (t[0], ends_tried[end_key(t[2])], t[1], t[2]))
            if not todo:
                print('no untried main path within', W, 'of the bottom', bottom, flush=True)
                break
            m, length, route = todo[0]
            delta = -5 * (T - length)
            rows, summ = lay_try(route, L, delta, codes, strip, bottom - ceil, bottom - 5)
            for row in rows:
                fh.write(json.dumps(row) + '\n')
            summ.update(route=route, length=length, from_M=m, lo=bottom - ceil, hi=bottom - 5, delta=delta)
            fh.write(json.dumps(summ) + '\n')
            fh.flush()
            tried.add((E.ident(route), length, delta))
            ends_tried[end_key(route)] += 1
            print(m, length, bottom, summ['extensions'], summ['summary'], 'works', sum(works(r) for r in rows),
                  summ['seconds'], len(todo) - 1, 'left', time.strftime('%H:%M:%S'), flush=True)


if __name__ == '__main__':
    assert BW.lay_try is lay_try
    main()
