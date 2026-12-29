"""The record's middle with its four middle segments replaced, both ends laid anew around it (issue 281).

Every known main path of 5,905 holds `record_middle.MIDDLE`: the end parts `6666` and `66664` around four middle
segments A B B C (A = 6666466636666, B = 666646646666, C = 6666366646666, C is A read backwards), all between joins
[4321].  Here the four are replaced by another run of four pieces (`stack.py`); if that still lays, every left end
and right end of up to L rows (`bare_middle.py`'s search: either may be empty) whose values make the main path worth
15 + DELTA (0: 5,905, -5: 5,906) and that lays without meeting a 1-cycle twice is settled exactly.

    python other_middles.py MIDS.json L DELTA JOINS CAP PROCS OUT_PREFIX

MIDS.json: a list of runs of four pieces.  OUT_PREFIX_k.jsonl gets the main paths of run k that are not dead (as in
two_ends.py); one JSON line per run is printed.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
import bare_middle as BM  # noqa: E402
import extend as E  # noqa: E402
from superperm.routes import lay, mirror  # noqa: E402
from two_ends import search  # noqa: E402

FRAME = ('6666[4321]', '[4321]66664')


def core_of(run: list[str]) -> str:
    return FRAME[0] + '[4321]'.join(run) + FRAME[1]


if __name__ == '__main__':
    mids, L, delta, spec = json.load(open(sys.argv[1])), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    cap, procs, prefix = int(float(sys.argv[5])), int(sys.argv[6]), sys.argv[7]
    codes = E.join_codes(spec)
    known = {E.ident(r) for r in E.known_routes(5905)}
    for k, X in enumerate(mids):
        core = core_of(X)
        t0 = time.time()
        lk = lay(core, 7)
        if lk is None:
            print(json.dumps(dict(k=k, mid=X, lays=False)), flush=True)
            continue
        total = 15 - lk.score
        count = {'extensions': 0}
        res, distinct, new, sec = search(BM.candidates([(mirror(core), total)], L, delta, codes, count), cap, procs,
                                         f'{prefix}_{k}.jsonl', known)
        print(json.dumps(dict(k=k, mid=X, lays=True, core_value=lk.score, M_core=len(lk.cycles),
                              ends_value=total + delta, laid=count['extensions'], res=res, distinct=distinct,
                              not_known=new, seconds=round(time.time() - t0))), flush=True)
