"""The ends of each start laid anew with a ceiling on M (issue 308: walk down into the band of M 420 to 600 from the
Pantone side).

`lay_up.py` (issue 303) turned over: the same candidates (STRIP rows cut at the right end of the route and of its
mirror image, every run of 1 to L rows laid back whose value is that of the rows cut, every join charged, plus DELTA;
the joins JOINS) and the same verdicts (`settle` with CAP nodes and, where that stops at its cap, the SAT finisher for
SECONDS), but a laid main path with more than MAX_M 1-cycles is not decided, only counted ("above").  One start at a
time; OUT gets the rows of the laid main paths that work or stay open and one summary line per start, written
together when the start is done; starts whose summary line is in OUT are skipped, so the run can stop and go on.

    python experiments/between_ends/lay_down.py STARTS.jsonl FIRST LAST L DELTA STRIP JOINS CAP SECONDS MAX_M OUT.jsonl
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lay_up as LU  # noqa: E402  (puts the repository, sym_chains and sat_finish on the path)
from chains import join_codes  # noqa: E402


def lay_start(route, L, delta, codes, strip, cap, seconds, max_m, i=0):
    from satfin import finish
    t0 = time.time()
    count = {"extensions": 0}
    tally, rows, above, byM = {}, [], 0, {}
    for e in LU.candidates([route], L, delta, codes, strip, count):
        m = len(LU.lay(e, 7).cycles)
        if m > max_m:
            above += 1
            continue
        byM[m] = byM.get(m, 0) + 1
        r, loops, nodes = LU.settle(e, 7, 0, cap)
        verdict, row = r, None
        if r == "open":
            f = finish(e, "full", seconds, "cadical195")
            verdict = "sat_" + f["result"]
            if f["result"] in ("works", "open"):
                row = dict(start=i, route=e, settle=r, sat=f["result"], sat_seconds=f["seconds"])
                if f["result"] == "works":
                    row.update(loops=f["loops"], string=f["string"])
        elif r == "works":
            row = dict(start=i, route=e, settle=r, loops=[int(x) for x in loops])
        tally[verdict] = tally.get(verdict, 0) + 1
        if row:
            row.update(M=m, rows=len(LU.parse(e)))
            rows.append(row)
    return rows, dict(start=i, summary=tally, extensions=count["extensions"], above=above,
                      decided_by_M={str(k): v for k, v in sorted(byM.items())}, seconds=round(time.time() - t0, 1))


def main(argv):
    src, first, last = argv[0], int(argv[1]), int(argv[2])
    L, delta, strip, codes = int(argv[3]), int(argv[4]), int(argv[5]), join_codes(argv[6])
    cap, seconds, max_m, out = int(float(argv[7])), float(argv[8]), int(argv[9]), argv[10]
    starts = [json.loads(x)["route"] for x in open(src) if x.strip()]
    done = set()
    if Path(out).exists():
        done = {json.loads(x)["start"] for x in open(out) if '"summary"' in x}
    with open(out, "a") as fh:
        for i in range(first, min(last, len(starts))):
            if i in done:
                continue
            rows, summ = lay_start(starts[i], L, delta, codes, strip, cap, seconds, max_m, i)
            for row in rows:
                fh.write(json.dumps(row) + "\n")
            fh.write(json.dumps(summ) + "\n")
            fh.flush()
            print(i, summ["extensions"], summ["above"], summ["summary"], summ["seconds"], flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
