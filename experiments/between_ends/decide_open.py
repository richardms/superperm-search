"""Settle the open main paths of an extension run again with a bigger node cap (issues 261 and 267).

usage: decide_open.py RUN.jsonl CAP > RUN_decide.out
One line for each main path that RUN.jsonl gives as open: its route, the result, the nodes, the cap, the seconds, and
the loops of a finish when it works.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm.forest import settle  # noqa: E402


def main(src: str, cap: int):
    for line in open(src):
        r = json.loads(line)
        if r['result'] != 'open':
            continue
        t0 = time.time()
        res, loops, nodes = settle(r['route'], 7, 0, cap)
        out = dict(route=r['route'], result=res, nodes=int(nodes), cap=cap, seconds=round(time.time() - t0, 1))
        if loops is not None and res == 'works':
            out['loops'] = [int(x) for x in loops]
        print(json.dumps(out), flush=True)


if __name__ == '__main__':
    main(sys.argv[1], int(float(sys.argv[2])))
