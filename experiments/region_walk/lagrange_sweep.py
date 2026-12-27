"""Big regions decided with the Lagrangian bound first (issue 206): sweeps of one string, and pairs of strings.

Each region is re-solved by `region_novel.novel` with `lagrange=True`: the bound of
`experiments/region_control/lagrange.py` answers "none" at once when it exceeds the region's budget, and otherwise
the SAT model runs with only the joins whose reduced cost fits the room the bound leaves, for at most SECONDS.  An
answer "none" proves that the region, with joins of at most 4 letters, holds no route of at most TARGET letters
(other than the forbidden ones, with `--novel`).

    python experiments/region_walk/lagrange_sweep.py sweep FILE SIZE TARGET SECONDS OUT.jsonl [--seed 1] [--novel MOST]
        [--worker W] [--workers K]
    python experiments/region_walk/lagrange_sweep.py pairs STRINGS PAIRS.jsonl FIELD MINC MAXC TARGET SECONDS OUT.jsonl
        [--worker W] [--workers K]

`sweep` takes the string of FILE (its first word) and the regions of `region.sweep` (issue 191): one grown from each
1-cycle over 1-cycles that share a 2-cycle, with region seed SEED (1 for strings from a file, as there).  It asks for
any string of at most TARGET letters, nothing forbidden; with `--novel MOST` it forbids instead the 98 published
classes of 5,905 (their renamings within reach, as issue 197) and enumerates up to MOST other strings a region.
`pairs` re-solves the regions between two strings of STRINGS ("published" for the 98 published classes, or a file
of strings such as Egan's 83 of 5,906, numbered as `family_relink.family`) that a pairs file of issue 199 or 202
lists under FIELD ("pairs" or "family"): each unordered pair once, from the end with the smaller cover
(`region_relink.jobs`), covers of MINC to MAXC 1-cycles, the cover as the region, nothing forbidden.

One line per region: `cycle` (its seed 1-cycle) or `a`, `b`, `a_sha`, `b_sha`, `cover`, `broken`, `region` (pairs);
`size`,
`target`, `seed`, `novel` (MOST, or 0); `nodes`, `budget` (letters the joins may take), `bound` (the Lagrangian
bound; the plain assignment bound when that alone is above the budget; null when the budget is below the number of
joins), `steps` (of the subgradient search), `proved` (by a bound alone, without SAT), `by` ("joins", "assignment",
"lagrange" or "sat": what decided it), `joins` (kept for SAT), `forbidden`, `expressible`, `again` (as issue 197),
`status` ("none", "time" or "found"), `found` (the strings) and `seconds`.  Workers take the seed 1-cycles (or the
starts) at their place modulo WORKERS; regions already in OUT are skipped, and OUT must hold the same settings.
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import random
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import family_relink as FR  # noqa: E402
import region_novel as N  # noqa: E402
import region_relink as RL  # noqa: E402

R = N.R


def region_of(cycle: str, size: int, nb: dict, seed: int = 1) -> set:
    """The region `region.sweep` grows from `cycle`."""
    return R.region_around(cycle, size, nb, random.Random(f"{seed}:{size}:{cycle}"))


def forbidden_in(route: list, free: set, cand: list, P) -> list:
    """The labelled strings of `cand` (from `region_novel.near`) whose broken steps all touch a freed 1-cycle."""
    mask = np.array([R.one_cycle(p) in free for p in P.list])
    r = np.array([P.index[p] for p in route])
    ok = mask[r[:-1]] | mask[r[1:]]
    return [lab for idx, lab in cand if np.all(ok[idx])]


def one(route: list, free: set, target: int, seconds: float, forbid: list = (), known: set = frozenset(),
        most: int = 1) -> dict:
    info = {}
    t0 = time.time()
    status, found, m, expressible, again = N.novel(route, free, list(forbid), set(known), 4, seconds, target=target,
                                                   most=most, lagrange=True, info=info)
    strings = [R.string_of(f) for f in found]
    assert not any(N.canon(s) in known for s in strings)
    return dict(nodes=m, budget=info.get("budget"), bound=info.get("bound"), steps=info.get("steps"),
                proved=info.get("proved", False), by=info.get("by"), joins=info.get("joins"), forbidden=len(forbid),
                expressible=expressible, again=again, status="found" if strings else status, found=strings,
                seconds=round(time.time() - t0, 2))


def _done(out: str, settings: dict, key) -> set:
    done = set()
    if os.path.exists(out):
        for x in open(out):
            r = json.loads(x)
            assert {k: r[k] for k in settings} == settings, "OUT holds other settings"
            done.add(key(r))
    return done


def sweep(a) -> None:
    s = Path(a.file).read_text().split()[0]
    n = len(set(s))
    route = R.route_of(s, n)
    assert R.string_of(route) == s, "the string must spell its own order of first occurrences"
    nb = R.neighbours(n)
    settings = dict(size=a.size, target=a.target, seed=a.seed, novel=a.novel)
    done = _done(a.out, settings, lambda r: r["cycle"])
    cand, known, P = [], set(), None
    if a.novel:
        pub = RL.published()
        P = N.Perms(n)
        cand, known = N.near(route, pub, P, 14 * a.size), set(pub)
    with open(a.out, "a") as fh:
        for i, c in enumerate(sorted(nb)):
            if i % a.workers != a.worker or c in done:
                continue
            free = region_of(c, a.size, nb, a.seed)
            forbid = forbidden_in(route, free, cand, P) if a.novel else []
            row = one(route, free, a.target, a.seconds, forbid, known, a.novel or 1)
            fh.write(json.dumps(dict(cycle=c, **settings, **row)) + "\n")
            fh.flush()


def pairs(a) -> None:
    keys = RL.published() if a.strings == "published" else FR.family(a.strings)
    rows = [json.loads(x) for x in (gzip.open(a.pairs, "rt") if a.pairs.endswith(".gz") else open(a.pairs))]
    jobs = [c for c in RL.jobs([dict(a=r["a"], pairs=r[a.field]) for r in rows], a.maxc) if c[0] >= a.minc]
    settings = dict(target=a.target, seed=0, novel=0)
    done = _done(a.out, settings, lambda r: (r["a"], r["b"]))
    with open(a.out, "a") as fh:
        for size, s, b, cover, broken in jobs:
            if s % a.workers != a.worker or (s, b) in done:
                continue
            route = R.route_of(keys[s], 7)
            row = one(route, set(cover), a.target, a.seconds)
            fh.write(json.dumps(dict(a=s, b=b, a_sha=RL.sha(keys[s]), b_sha=RL.sha(keys[b]), cover=size,
                                     broken=broken, region=sorted(cover), size=size, **settings, **row)) + "\n")
            fh.flush()


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="mode", required=True)
    sw = sub.add_parser("sweep")
    sw.add_argument("file")
    sw.add_argument("size", type=int)
    sw.add_argument("target", type=int)
    sw.add_argument("seconds", type=float)
    sw.add_argument("out")
    sw.add_argument("--seed", type=int, default=1)
    sw.add_argument("--novel", type=int, default=0)
    pa = sub.add_parser("pairs")
    pa.add_argument("strings")
    pa.add_argument("pairs")
    pa.add_argument("field", choices=["pairs", "family"])
    pa.add_argument("minc", type=int)
    pa.add_argument("maxc", type=int)
    pa.add_argument("target", type=int)
    pa.add_argument("seconds", type=float)
    pa.add_argument("out")
    for p in (sw, pa):
        p.add_argument("--worker", type=int, default=0)
        p.add_argument("--workers", type=int, default=1)
    a = ap.parse_args(argv)
    (sweep if a.mode == "sweep" else pairs)(a)


if __name__ == "__main__":
    main()
