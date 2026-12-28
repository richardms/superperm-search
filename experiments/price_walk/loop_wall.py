"""The walls at the edges of the band of M 420 to 600 (issue 257): can one region re-solve take a string across?

`price_walk.resolve` at the true length (D 1, MU 0) with `sideways` and a slack asks, within a region, for another
string of at most TARGET letters; with `loops` HI it must have at most HI loops X, with `fewest` LO at least LO.  From
a string of the record's kind whose X is above HI that asks for a string with fewer loops, whose main path holds at
least 720 - 5 HI of the 1-cycles; from the Pantone side, with X below LO, for one with more loops.  "none" proves that
no string of at most TARGET letters differs from the start only inside the region (joins of at most four letters)
and has its loops in the window.

    python experiments/price_walk/loop_wall.py sweep START TARGET SIZE SECONDS OUT.jsonl --loops [LO:]HI [--every 10]
        [--seed 1] [--worker W] [--workers K] [--card kmtotalizer]
    python experiments/price_walk/loop_wall.py shed START SIZE SECONDS OUT.jsonl [--slack 2] [--steps 40] [--every 10]
        [--seed 1] [--down] [--gain] [--card kmtotalizer]

START as in price_walk.py (`published:I`, `FILE:I`, `WALK.jsonl:I` or `RUN:I`); the start's loops must lie outside
the window, unless TARGET is below the start's length (issue 261: a string found is then shorter, so another
string).  The regions are grown with `lagrange_sweep.region_of` (region seed SEED) from every EVERY-th 1-cycle in
sorted order; workers take them at their place modulo WORKERS, and regions already in OUT are skipped.  One line per
region: `cycle`, the settings (`start`, `target`, `size`, `seconds`, `seed`, `every`, `loops`, `fewest_loops`,
`card`), the start's `L` and `X`, then `status` ("found", "none" or "time"), `seconds_used`, `nodes`, `budget`,
`bound`, `joins` and `by` as price_walk.py writes them, and for a string found its counts and `string`.

`shed` walks across the band from the record's side, one loop at a time: each step asks the regions (those of
`sweep`, in an order drawn from random.Random(SEED) for each step) for a string with at least one loop fewer than the
walk's string and at most its letters plus s, for s = 0, 1, ..., SLACK in turn, and takes the first one found.  With
`--down` a pass at the true length follows over the same regions (`price_walk.resolve` at D 1, MU 0 with `loops` the
new string's own), taking every shorter string found.  With `--gain` the walk goes the other way, from the Pantone
side: each step asks for at least one loop more, and the pass after it keeps at least the new string's loops.  The
walk stops when no region gives a step.  OUT gets a first
line with the settings and the start's counts, then one line per region asked: `step`, `phase` ("shed" or "down"),
`slack`, `cycle`, `status`, `seconds_used` and the rest as above; a string taken adds its counts and `string`.
"""
from __future__ import annotations

import argparse
import json
import os
import random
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
    another string, unless the target is shorter than the start (issue 261): any string found is then shorter."""
    x0 = PW.counts(route)["X"]
    slack = target - PW.cost_of(route, 1, 0)
    if slack >= 0 and (lo is None or x0 >= lo) and (hi is None or x0 <= hi):
        raise ValueError(f"the start's {x0} loops lie inside the window {lo}:{hi} and the target is not shorter")
    return PW.resolve(route, free, 1, 0, seconds, card=card, sideways=True, slack=slack, loops=hi, fewest=lo)


def done(out: Path, settings: dict) -> set:
    seen = set()
    if out.exists():
        for line in out.read_text().splitlines():
            r = json.loads(line)
            assert {k: r[k] for k in settings} == settings, (out, r["cycle"])
            seen.add(r["cycle"])
    return seen


def sweep(a) -> None:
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


def shed(a) -> None:
    route = PW.settle(PW.start_string(a.start))
    nb = R.neighbours(7)
    chosen = sorted(nb)[::a.every]
    rng = random.Random(a.seed)
    with open(a.out, "w") as fh:
        def write(row):
            fh.write(json.dumps(row) + "\n")
            fh.flush()
        write(dict(step=0, mode="shed", start=a.start, size=a.size, seconds=a.seconds, seed=a.seed, every=a.every,
                   slack=a.slack, down=a.down, gain=a.gain, card=a.card, **PW.counts(route)))
        for step in range(1, a.steps + 1):
            order = list(chosen)
            rng.shuffle(order)
            c = PW.counts(route)
            taken = None
            for s in range(a.slack + 1):
                for cyc in order:
                    t0 = time.time()
                    lo, hi = (c["X"] + 1, None) if a.gain else (None, c["X"] - 1)
                    status, new, info = one(route, LS.region_of(cyc, a.size, nb, a.seed), c["L"] + s, a.seconds,
                                            lo, hi, a.card)
                    row = dict(step=step, phase="shed", slack=s, cycle=cyc, status=status,
                               seconds_used=round(time.time() - t0, 2), **info)
                    if new is not None:
                        taken = new
                        row.update(**PW.counts(new), string=R.string_of(new))
                    write(row)
                    if taken is not None:
                        break
                if taken is not None:
                    break
            if taken is None:
                break
            route = taken
            if a.down:
                for cyc in order:
                    t0 = time.time()
                    x = PW.counts(route)["X"]
                    status, new, info = PW.resolve(route, LS.region_of(cyc, a.size, nb, a.seed), 1, 0, a.seconds,
                                                   card=a.card, **(dict(fewest=x) if a.gain else dict(loops=x)))
                    row = dict(step=step, phase="down", slack=0, cycle=cyc, status=status,
                               seconds_used=round(time.time() - t0, 2), **info)
                    if new is not None:
                        route = new
                        row.update(**PW.counts(new), string=R.string_of(new))
                    write(row)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sw = sub.add_parser("sweep")
    sw.add_argument("start")
    sw.add_argument("target", type=int)
    sw.add_argument("size", type=int)
    sw.add_argument("seconds", type=float)
    sw.add_argument("out")
    sw.add_argument("--loops", required=True, help="HI or LO:HI: the window of loops X a string found must keep")
    sw.add_argument("--worker", type=int, default=0)
    sw.add_argument("--workers", type=int, default=1)
    sh = sub.add_parser("shed")
    sh.add_argument("start")
    sh.add_argument("size", type=int)
    sh.add_argument("seconds", type=float)
    sh.add_argument("out")
    sh.add_argument("--slack", type=int, default=2)
    sh.add_argument("--steps", type=int, default=40)
    sh.add_argument("--down", action="store_true")
    sh.add_argument("--gain", action="store_true", help="a loop more a step (from the Pantone side)")
    for p in (sw, sh):
        p.add_argument("--every", type=int, default=10)
        p.add_argument("--seed", type=int, default=1)
        p.add_argument("--card", choices=R.CARDS, default="mtotalizer")
    a = ap.parse_args(argv)
    (sweep if a.cmd == "sweep" else shed)(a)


if __name__ == "__main__":
    main()
