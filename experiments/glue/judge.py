"""Each glued main path once, settled (issue 273).

    python judge.py GLUED.jsonl CAP PROCS OUT.jsonl

GLUED.jsonl: the output of glue.py.  Main paths are taken once per value and ordered 1-cycles, with the mirror
image (`extend.ident`), the first spelling met. Different row splits can give one order different values.
Each goes to the exact loop solver `settle` with CAP nodes. OUT gets
every one that is not dead (the glue.py fields, then result, nodes, and known: one of the 28 known main paths of
5,905); the last line printed gives the count of every (result, value, known).
"""
from __future__ import annotations

import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'experiments' / 'between_ends'))
import extend as E  # noqa: E402

KNOWN = {E.ident(r) for r in E.known_routes(5905)}


def run(a):
    text, cap = a
    r, loops, nodes = E.settle(text, 7, 0, cap)
    return text, r, int(nodes)


def judge(rows, cap, procs, out):
    """Settle each main path of `rows` (dicts of glue.py) once per value; write the ones not dead to `out`; -> counts."""
    first = {}
    n = 0
    for r in rows:
        n += 1
        first.setdefault((r['value'], E.ident(r['route'])), r)
    by_route = {r['route']: (key, r) for key, r in first.items()}
    res = {}
    with Pool(procs) as p, open(out, 'w') as f:
        for text, r, nodes in p.imap_unordered(run, [(v['route'], cap) for v in first.values()], chunksize=20):
            (value, ident), row = by_route[text]
            v = dict(row)
            v.update(result=r, nodes=nodes, known=value == 15 and ident in KNOWN)
            key = (r, v['value'], v['known'])
            res[key] = res.get(key, 0) + 1
            if r != 'dead':
                f.write(json.dumps(v) + '\n')
    return n, len(first), res


if __name__ == '__main__':
    src, cap, procs, out = sys.argv[1], int(float(sys.argv[2])), int(sys.argv[3]), sys.argv[4]
    t0 = time.time()
    n, distinct, res = judge((json.loads(line) for line in open(src)), cap, procs, out)
    print(json.dumps(dict(glued=n, distinct=distinct, counts=[[*k, v] for k, v in sorted(res.items())],
                          seconds=round(time.time() - t0))), flush=True)
