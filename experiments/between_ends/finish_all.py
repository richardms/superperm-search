"""Every finish of every working main path of extension runs, the strings, and which classes are new (issue 267).

usage: finish_all.py OUT.jsonl RUN.jsonl...

A main path works if its line in RUN.jsonl says so, or if RUN_decide.out (`decide_open.py`) says so for an open one.
Main paths are taken once (`extend.ident`: the same for every spelling and for the mirror image), in the order the
runs give them.  For each: every finish (`experiments/cross_finish/every.py`), the string built from it and checked,
its class (`region_novel.canon`: symbols renamed in order of appearance, the smaller of the two directions), and
whether the class is stored in data/ (`stored_strings.stored`).  One line a string: run, path (its number here),
route, M (1-cycles on the main path), L, every (complete: the list of finishes is proved whole), finishes, loops,
sha (sha256 of the class, 16 digits), new, string (the class).
"""
from __future__ import annotations

import collections
import hashlib
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
for d in ('cross_finish', 'between_ends', 'sym_chains', 'region_walk', 'region_control', 'price_walk'):
    sys.path.insert(0, str(ROOT / 'experiments' / d))
import every as EV  # noqa: E402
import extend  # noqa: E402
import region_novel as N  # noqa: E402
import stored_strings as SS  # noqa: E402
from superperm.routes import build_string  # noqa: E402

TOKEN = re.compile(r'\d|\[\d+\]')


def working(runs) -> dict:
    """ident -> (route, run) for every main path that works, first spelling met."""
    paths = {}
    for f in runs:
        for x in open(f):
            r = json.loads(x)
            if r['result'] == 'works':
                paths.setdefault(extend.ident(r['route']), (r['route'], Path(f).stem))
        dec = Path(str(f).replace('.jsonl', '_decide.out'))
        if dec.exists():
            for x in open(dec):
                d = json.loads(x)
                if d['result'] == 'works':
                    paths.setdefault(extend.ident(d['route']), (d['route'], Path(f).stem))
    return paths


def main(out: str, runs: list, root: Path = ROOT):
    paths = working(runs)
    t0 = time.time()
    stored = {}
    count = collections.Counter()
    with open(out, 'w') as fh:
        for i, (key, (route, run)) in enumerate(paths.items()):
            r = EV.every(route, cap=50_000_000, most=100_000)
            m = sum(int(x) for x in TOKEN.findall(route) if not x.startswith('['))
            count['paths'] += 1
            count[r['result']] += 1
            for loops in r['finishes']:
                s = build_string(route, loops)
                assert s is not None and N.is_superpermutation(s, 7), (route, loops)
                k = N.canon(s)
                if len(k) not in stored:
                    stored[len(k)] = set(SS.stored(len(k), 7, root))
                new = k not in stored[len(k)]
                count['strings'] += 1
                count['new' if new else 'stored'] += 1
                fh.write(json.dumps(dict(run=run, path=i, route=route, M=m, L=len(k), every=r['result'],
                                         finishes=len(r['finishes']), loops=[int(q) for q in loops],
                                         sha=hashlib.sha256(k.encode()).hexdigest()[:16], new=new, string=k)) + '\n')
    print(json.dumps(dict(count, seconds=round(time.time() - t0))))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
