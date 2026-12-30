"""The ends of each start laid anew with a floor on M (issue 303: walk up into the band of M 420 to 600).

The candidates and verdicts of `lay_each.py` (issue 289): STRIP rows cut at the right end of the route and of its
mirror image, every run of 1 to L rows laid back whose value is that of the rows cut plus DELTA (DELTA -5: one letter
longer), the joins JOINS; each laid main path decided by `settle` with CAP nodes and, where that stops at its cap,
by the SAT finisher (SECONDS).  Here a laid main path with fewer than MIN_M 1-cycles is not decided, only counted
("below"), and the value of the rows cut charges every join (`cut_end`: a join of w letters costs 5 (w - 3);
`extend.candidates` charged only joins of four letters, Codex's pull request 302).  One start at a time; OUT gets the
rows of the laid main paths that work or stay open and one summary line per start, written together when the start
is done; starts whose summary line is in OUT are skipped, so the run can stop and go on.

    python experiments/between_ends/lay_up.py STARTS.jsonl FIRST LAST L DELTA STRIP JOINS CAP SECONDS MIN_M OUT.jsonl
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "sym_chains"))
sys.path.insert(0, str(ROOT / "experiments" / "between_ends"))
if str(ROOT / "experiments" / "sat_finish") not in sys.path:
    sys.path.append(str(ROOT / "experiments" / "sat_finish"))
import extend as E  # noqa: E402
from chains import join_codes  # noqa: E402
from superperm.forest import settle  # noqa: E402
from superperm.routes import lay, mirror, parse, unparse  # noqa: E402


def join_cost(j: str) -> int:
    """A join of w letters costs 5 (w - 3) (none at the open end): lay.score = M - 5 (R + sum(len(join) - 3))."""
    return 5 * (len(j) - 3) if j else 0


def cut_end(text: str, strip: int, delta: int):
    """The route with STRIP rows cut off its right end, and the value to lay back: that of the rows cut, the join into
    them included, plus DELTA.  (Frozen `extend.candidates` charged only joins of four letters: a join of five or six
    letters in the cut gave a wrong target; Codex, pull request 302.)"""
    if not strip:
        return text, delta
    rows = parse(text)
    want = delta + sum(d - 5 - join_cost(j) for d, j in rows[-strip:]) - join_cost(rows[-strip - 1][1])
    rows = rows[:-strip]
    rows[-1] = (rows[-1][0], "")
    cut = unparse(rows)
    assert lay(cut, 7).score + want - delta == lay(text, 7).score, (text, strip)
    return cut, want


def candidates(routes, L, delta, codes, strip, count):
    """`extend.candidates` with the corrected budget: each distinct extension once, both ends."""
    seen = set()
    for route in routes:
        for side, text in (("right", route), ("left", mirror(route))):
            cut, want = cut_end(text, strip, delta)
            for e, key in E.extensions(cut, L, want, codes, True):
                if key not in seen:
                    seen.add(key)
                    count["extensions"] += 1
                    yield e


def lay_start(route, L, delta, codes, strip, cap, seconds, min_m, i=0):
    from satfin import finish
    t0 = time.time()
    count = {"extensions": 0}
    tally, rows, below, byM = {}, [], 0, {}
    for e in candidates([route], L, delta, codes, strip, count):
        m = len(lay(e, 7).cycles)
        if m < min_m:
            below += 1
            continue
        byM[m] = byM.get(m, 0) + 1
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
            row.update(M=m, rows=len(parse(e)))
            rows.append(row)
    return rows, dict(start=i, summary=tally, extensions=count["extensions"], below=below,
                      decided_by_M={str(k): v for k, v in sorted(byM.items())}, seconds=round(time.time() - t0, 1))


def main(argv):
    src, first, last = argv[0], int(argv[1]), int(argv[2])
    L, delta, strip, codes = int(argv[3]), int(argv[4]), int(argv[5]), join_codes(argv[6])
    cap, seconds, min_m, out = int(float(argv[7])), float(argv[8]), int(argv[9]), argv[10]
    starts = [json.loads(x)["route"] for x in open(src) if x.strip()]
    done = set()
    if Path(out).exists():
        done = {json.loads(x)["start"] for x in open(out) if '"summary"' in x}
    with open(out, "a") as fh:
        for i in range(first, min(last, len(starts))):
            if i in done:
                continue
            rows, summ = lay_start(starts[i], L, delta, codes, strip, cap, seconds, min_m, i)
            for row in rows:
                fh.write(json.dumps(row) + "\n")
            fh.write(json.dumps(summ) + "\n")
            fh.flush()
            print(i, summ["extensions"], summ["below"], summ["summary"], summ["seconds"], flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
