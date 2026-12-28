"""The walls at the edges of the band of M 420 to 600 (issue 257): can one region re-solve take a string across?

`price_walk.resolve` at the true length (D 1, MU 0) with `sideways` and a slack asks, within a region, for another
string of at most TARGET letters; with `loops` HI it must have at most HI loops X, with `fewest` LO at least LO.  From
a string of the record's kind whose X is above HI that asks for a string with fewer loops, whose main path holds at
least 720 - 5 HI of the 1-cycles; from the Pantone side, with X below LO, for one with more loops.  "none" proves that
no string of at most TARGET letters differs from the start only inside the region (joins of at most four letters)
and has its loops in the window.

    python experiments/price_walk/loop_wall.py START TARGET SIZE SECONDS OUT.jsonl --loops [LO:]HI [--every 10]
        [--seed 1] [--worker W] [--workers K] [--card kmtotalizer]

START as in price_walk.py (`published:I`, `FILE:I`, `WALK.jsonl:I` or `RUN:I`); the start's loops must lie outside
the window.  The regions are grown with `lagrange_sweep.region_of` (region seed SEED) from every EVERY-th 1-cycle in
sorted order; workers take them at their place modulo WORKERS, and regions already in OUT are skipped.  One line per
region: `cycle`, the settings (`start`, `target`, `size`, `seconds`, `seed`, `every`, `loops`, `fewest_loops`,
`card`), the start's `L` and `X`, then `status` ("found", "none" or "time"), `seconds_used`, `nodes`, `budget`,
`bound`, `joins` and `by` as price_walk.py writes them, and for a string found its counts and `string`.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import price_walk as PW  # noqa: E402

R, LS = PW.R, PW.LS


def window(loops: str) -> tuple:
    """'HI' or 'LO:HI' (each a number; an empty LO or HI leaves that side open) -> (lo, hi)."""
    lo, hi = loops.split(":") if ":" in loops else ("", loops)
    return (int(lo) if lo else None), (int(hi) if hi else None)


def one(route: list, free: set, target: int, seconds: float, lo: int | None, hi: int | None,
        card: str = "mtotalizer") -> tuple:
    """-> (status, new route or None, info): is there, within the region, a string of at most `target` letters
    whose loops lie in [lo, hi]?  The start's own loops must lie outside the window, so that any such string is
    another string."""
    x0 = PW.counts(route)["X"]
    if (lo is None or x0 >= lo) and (hi is None or x0 <= hi):
        raise ValueError(f"the start's {x0} loops lie inside the window {lo}:{hi}")
    slack = target - PW.cost_of(route, 1, 0)
    return PW.resolve(route, free, 1, 0, seconds, card=card, sideways=True, slack=slack, loops=hi, fewest=lo)


def done(out: Path, settings: dict) -> set:
    seen = set()
    if out.exists():
        for line in out.read_text().splitlines():
            r = json.loads(line)
            assert {k: r[k] for k in settings} == settings, (out, r["cycle"])
            seen.add(r["cycle"])
    return seen


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("start")
    ap.add_argument("target", type=int)
    ap.add_argument("size", type=int)
    ap.add_argument("seconds", type=float)
    ap.add_argument("out")
    ap.add_argument("--loops", required=True, help="HI or LO:HI: the window of loops X a string found must keep")
    ap.add_argument("--every", type=int, default=10)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--worker", type=int, default=0)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--card", choices=R.CARDS, default="mtotalizer")
    a = ap.parse_args(argv)
    lo, hi = window(a.loops)
    route = PW.settle(PW.start_string(a.start))
    c0 = PW.counts(route)
    nb = R.neighbours(7)
    chosen = sorted(nb)[::a.every]
    settings = dict(start=a.start, target=a.target, size=a.size, seconds=a.seconds, seed=a.seed, every=a.every,
                    loops=hi, fewest_loops=lo, card=a.card)
    out = Path(a.out)
    seen = done(out, settings)
    with open(out, "a") as fh:
        for i, cyc in enumerate(chosen):
            if i % a.workers != a.worker or cyc in seen:
                continue
            t0 = time.time()
            status, new, info = one(route, LS.region_of(cyc, a.size, nb, a.seed), a.target, a.seconds, lo, hi, a.card)
            row = dict(cycle=cyc, **settings, L=c0["L"], X=c0["X"], status=status,
                       seconds_used=round(time.time() - t0, 2), **info)
            if new is not None:
                row.update(found=PW.counts(new), string=R.string_of(new))
            fh.write(json.dumps(row) + "\n")
            fh.flush()
            os.fsync(fh.fileno())


if __name__ == "__main__":
    main()
