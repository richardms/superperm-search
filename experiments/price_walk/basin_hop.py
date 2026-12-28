"""Basin hopping for the price walk (issue 247): a kick uphill, a local descent, and back if nothing was gained.

A price walk (`price_walk.py`, issue 140) stops where no region it draws holds a cheaper string.  Basin hopping
(Wales and Doye, 1997) and iterated local search leave such a local optimum on purpose: each attempt takes a "kick",
another string of the region of at most SLACK more changed cost (`price_walk.resolve` with `sideways=True` and
`slack`), then descends with DOWN regions grown from 1-cycles of the kicked region, each asked for a cheaper string
(the walk's steps).  If the attempt ends below the best string so far it is kept; otherwise the next attempt starts
from the best string again.  Every query bars the strings the run has met, so a descent cannot fall back into the
string it was kicked out of, and no string is met twice.

    python experiments/price_walk/basin_hop.py START D MU SIZE SECONDS ATTEMPTS DOWN SLACK SEED OUT.jsonl
        [--cap Y|start] [--card kmtotalizer]

START, D, MU, SIZE, SECONDS, `--cap` and `--card` are those of `price_walk.py`.  The regions come from
random.Random(SEED): a kick grows its region (`lagrange_sweep.region_of`) from a 1-cycle drawn from all 720 and a
region seed; each descent region grows from a 1-cycle drawn from the kick's region and a region seed.  An attempt
whose kick finds nothing has no descent.

OUT gets a first line with the settings and the start's counts, then one line a region: `attempt`, `phase` ("kick"
or "down"), `cycle`, `region_seed`, `status` ("found", "none" or "time"), `seconds` and the answer's `nodes`,
`budget`, `bound`, `by`, `joins`; a move adds the string's counts (`L`, `X`, `Y`, `w3`, `w4`, `more`), `cost` and
`string`.  Each attempt ends with a line `phase` "end": `cost` (where it ended), `best` (the best cost after it) and
`kept` (whether it ended below the best before it).
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import price_walk as PW  # noqa: E402

R, LS = PW.R, PW.LS


def hop(start: str, d: int, mu: int, size: int, seconds: float, attempts: int, down: int, slack: int, seed: int,
        out: str, cap: str | None = None, card: str = "mtotalizer") -> None:
    PW.check_price(d, mu)
    R.card_encoding(card)
    if slack < 1:
        raise ValueError("a kick needs a slack of at least 1 (0 is a sideways step: price_walk.py --sideways)")
    best = PW.settle(PW.start_string(start))
    nb = R.neighbours(7)
    cycles = sorted(nb)
    rng = random.Random(seed)
    ymax = None if cap is None else (PW.counts(best)["Y"] if cap == "start" else int(cap))
    met = {R.string_of(best)}

    def line(fh, **row):
        fh.write(json.dumps(row) + "\n")
        fh.flush()

    def moved(row, route):
        met.add(R.string_of(route))
        row.update(**PW.counts(route), cost=PW.cost_of(route, d, mu), string=R.string_of(route))

    with open(out, "w") as fh:
        head = dict(attempt=0, start=start, D=d, MU=mu, size=size, seconds=seconds, attempts=attempts, down=down,
                    slack=slack, seed=seed, cap=ymax, **PW.counts(best), cost=PW.cost_of(best, d, mu))
        if card != "mtotalizer":
            head["card"] = card
        line(fh, **head)
        for attempt in range(1, attempts + 1):
            cyc = rng.choice(cycles)
            region_seed = rng.randrange(10 ** 9)
            kick = LS.region_of(cyc, size, nb, region_seed)
            t0 = time.time()
            status, new, info = PW.resolve(best, kick, d, mu, seconds, cap=ymax, card=card, sideways=True,
                                           barred=frozenset(met), slack=slack)
            row = dict(attempt=attempt, phase="kick", cycle=cyc, region_seed=region_seed, status=status,
                       seconds=round(time.time() - t0, 2), **info)
            cur = best
            if status == "found":
                cur = new
                moved(row, cur)
            line(fh, **row)
            if status == "found":
                inside = sorted(kick)
                for _ in range(down):
                    c2 = rng.choice(inside)
                    rs2 = rng.randrange(10 ** 9)
                    free = LS.region_of(c2, size, nb, rs2)
                    t0 = time.time()
                    status, new, info = PW.resolve(cur, free, d, mu, seconds, cap=ymax, card=card,
                                                   barred=frozenset(met))
                    row = dict(attempt=attempt, phase="down", cycle=c2, region_seed=rs2, status=status,
                               seconds=round(time.time() - t0, 2), **info)
                    if status == "found":
                        cur = new
                        moved(row, cur)
                    line(fh, **row)
            kept = PW.cost_of(cur, d, mu) < PW.cost_of(best, d, mu)
            if kept:
                best = cur
            line(fh, attempt=attempt, phase="end", cost=PW.cost_of(cur, d, mu), best=PW.cost_of(best, d, mu),
                 kept=kept)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("start")
    ap.add_argument("d", type=int)
    ap.add_argument("mu", type=int)
    ap.add_argument("size", type=int)
    ap.add_argument("seconds", type=float)
    ap.add_argument("attempts", type=int)
    ap.add_argument("down", type=int)
    ap.add_argument("slack", type=int)
    ap.add_argument("seed", type=int)
    ap.add_argument("out")
    ap.add_argument("--cap", default=None, help="most letters of joins beyond two: a number, or 'start'")
    ap.add_argument("--card", choices=R.CARDS, default="mtotalizer", help="encoding of the budgets (issue 230)")
    a = ap.parse_args(argv)
    hop(a.start, a.d, a.mu, a.size, a.seconds, a.attempts, a.down, a.slack, a.seed, a.out, a.cap, a.card)


if __name__ == "__main__":
    main()
