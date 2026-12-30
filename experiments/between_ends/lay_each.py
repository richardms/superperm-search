"""The ends of each main path laid anew, one start at a time, every laid main path decided (issue 289).

The same candidates as `extend.py` (issue 50): STRIP rows cut at one end (the right end, then the left through the
mirror image), every run of 1 to L rows whose value is that of the rows cut plus DELTA laid back with the joins
JOINS, each distinct extension once.  Each is decided by the exact loop solver (`settle`, CAP nodes) and, where that
stops at its cap, by the SAT finisher (`satfin.finish`, SECONDS).  `extend.py` gives every job of every start to one
pool at once, which ran out of memory on starts deep inside the gap in M; this takes one start at a time and can be
stopped and started again: starts whose summary line is in OUT are skipped.

    python experiments/between_ends/lay_each.py STARTS.jsonl FIRST LAST L DELTA STRIP JOINS CAP SECONDS OUT.jsonl

STARTS.jsonl: one main path a line ("route"); starts FIRST .. LAST-1 are laid.  OUT.jsonl gets a line for each laid
main path that works or stays open ("start", "route", "settle", "sat" and "sat_seconds" when the SAT finisher was
asked, "loops" of the finish found and, from the SAT finisher, "string", then "M" and "rows"), and one summary line
per start: "summary" (the verdicts: "works", "dead" from `settle`; "sat_works", "sat_dead", "sat_open"),
"extensions" (main paths laid) and "seconds".
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "sym_chains"))
if str(ROOT / "experiments" / "sat_finish") not in sys.path:   # appended: its folder must not shadow others
    sys.path.append(str(ROOT / "experiments" / "sat_finish"))
import extend as E  # noqa: E402
from chains import join_codes  # noqa: E402
from superperm.forest import settle  # noqa: E402
from superperm.routes import lay, parse  # noqa: E402


def lay_start(route: str, L: int, delta: int, codes, strip: int, cap: int, seconds: float, i: int = 0):
    """-> (rows of the laid main paths that work or stay open, summary line) for one start."""
    from satfin import finish            # PySAT, only when the loop solver stops at its cap
    t0 = time.time()
    count = {"extensions": 0}
    tally, rows = {}, []
    for e in E.candidates([route], L, delta, codes, strip, count):
        r, loops, nodes = settle(e, 7, 0, cap)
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
            row.update(M=len(lay(e, 7).cycles), rows=len(parse(e)))
            rows.append(row)
    return rows, dict(start=i, summary=tally, extensions=count["extensions"], seconds=round(time.time() - t0, 1))


def main(argv):
    src, first, last = argv[0], int(argv[1]), int(argv[2])
    L, delta, strip, codes = int(argv[3]), int(argv[4]), int(argv[5]), join_codes(argv[6])
    cap, seconds, out = int(float(argv[7])), float(argv[8]), argv[9]
    starts = [json.loads(x)["route"] for x in open(src) if x.strip()]
    done = set()
    if Path(out).exists():
        done = {json.loads(x)["start"] for x in open(out) if '"summary"' in x}
    with open(out, "a") as fh:
        for i in range(first, min(last, len(starts))):
            if i in done:
                continue
            rows, summ = lay_start(starts[i], L, delta, codes, strip, cap, seconds, i)
            for row in rows:
                fh.write(json.dumps(row) + "\n")
            fh.write(json.dumps(summ) + "\n")
            fh.flush()
            print(i, summ["extensions"], summ["summary"], summ["seconds"], flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
