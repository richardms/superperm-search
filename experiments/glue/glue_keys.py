"""Glue two word lists and settle each glued main path once by its value and its order of 1-cycles (issue 281).

    python glue_keys.py A.txt B.txt CODES MINVALUE LEAST CAP PROCS OUT.jsonl [MAXVALUE]

The gluings are those of glue.py (CODES all3 or all4: the joins tried as glue; values MINVALUE to MAXVALUE that
are multiples of 5; at least LEAST rows from each word), taken as they come with no file of them: a main path is
kept once for each (value, `extend.ident`), with its first spelling (one order of 1-cycles can come at two values,
Codex on issue 273).  Each is given to the exact loop solver `settle` with CAP nodes.  OUT gets every one (the
glue.py fields, then result, nodes, and known: one of the 28 known main paths of 5,905); the last line printed gives
the gluings by the length of their glue and their value, and the count of every (result, value, known).
"""
from __future__ import annotations

import collections
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / 'experiments' / 'between_ends'))
import extend as E  # noqa: E402
import glue as GL  # noqa: E402


def keyed(gluings):
    """-> (the first gluing of each (value, ident) in order met, Counter of all gluings by (glue length, value))."""
    cache, first, by = {}, {}, collections.Counter()
    for r in gluings:
        by[(len(r['join']), r['value'])] += 1
        t = r['route']
        k = cache.get(t)
        if k is None:
            k = cache[t] = E.ident(t)
        first.setdefault((r['value'], k), r)
    return list(first.values()), by


def run(a):
    i, text, cap = a
    r, loops, nodes = E.settle(text, 7, 0, cap)
    return i, r, int(nodes)


def settle_all(rows, cap, procs):
    """-> rows with result, nodes and known added, in the order given."""
    known = {E.ident(r) for r in E.known_routes(5905)}
    out = [None] * len(rows)
    with Pool(procs) as p:
        for i, r, nodes in p.imap_unordered(run, [(i, v['route'], cap) for i, v in enumerate(rows)], chunksize=10):
            out[i] = dict(rows[i], result=r, nodes=nodes, known=E.ident(rows[i]['route']) in known)
    return out


if __name__ == '__main__':
    fa, fb, spec, minv, least = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
    cap, procs, out = int(float(sys.argv[6])), int(sys.argv[7]), sys.argv[8]
    maxv = int(sys.argv[9]) if len(sys.argv) > 9 else 10 ** 9
    A = [x.split()[0] for x in open(fa) if x.strip()]
    B = [x.split()[0] for x in open(fb) if x.strip()]
    t0 = time.time()
    rows, by = keyed(GL.glue(A, B, spec, minv, least, maxv))
    done = settle_all(rows, cap, procs)
    with open(out, 'w') as f:
        f.write(''.join(json.dumps(v) + '\n' for v in done))
    res = collections.Counter((v['result'], v['value'], v['known']) for v in done)
    print(json.dumps(dict(glued=sum(by.values()), by_glue=[[*k, n] for k, n in sorted(by.items())], keys=len(rows),
                          counts=[[*k, n] for k, n in sorted(res.items())], seconds=round(time.time() - t0))))
