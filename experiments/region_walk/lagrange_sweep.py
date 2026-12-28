"""Big regions decided with the Lagrangian bound first (issue 206): sweeps of one string, and pairs of strings.

Each region is re-solved by `region_novel.novel` with `lagrange=True`: the bound of
`experiments/region_control/lagrange.py` answers "none" at once when it exceeds the region's budget, and otherwise
the SAT model runs with only the joins whose reduced cost fits the room the bound leaves, for at most SECONDS.  An
answer "none" proves that the region, with joins of at most 4 letters, holds no route of at most TARGET letters
(other than the forbidden ones, with `--novel`).

    python experiments/region_walk/lagrange_sweep.py sweep FILE SIZE TARGET SECONDS OUT.jsonl [--seed 1] [--novel MOST]
        [--known KNOWN] [--worker W] [--workers K] [--card kmtotalizer]
    python experiments/region_walk/lagrange_sweep.py around STRINGS SIZE TARGET SECONDS OUT.jsonl [--every 90]
        [--seed 1] [--novel MOST] [--known KNOWN] [--worker W] [--workers K] [--card kmtotalizer]
    python experiments/region_walk/lagrange_sweep.py pairs STRINGS PAIRS.jsonl FIELD MINC MAXC TARGET SECONDS OUT.jsonl
        [--worker W] [--workers K] [--card kmtotalizer]
    python experiments/region_walk/lagrange_sweep.py twice STRINGS SIZE TARGET SECONDS OUT.jsonl [--every 90] [--seed 1]
        [--worker W] [--workers K] [--card kmtotalizer]

`sweep` takes the string of FILE (its first word) and the regions of `region.sweep` (issue 191): one grown from each
1-cycle over 1-cycles that share a 2-cycle, with region seed SEED (1 for strings from a file, as there).  It asks for
any string of at most TARGET letters, nothing forbidden; with `--novel MOST` it forbids instead the 98 published
classes of 5,905 (their renamings within reach, as issue 197) and enumerates up to MOST other strings a region.
With `--known KNOWN` as well (issue 216) the classes of the file KNOWN take the place of the 98 published ones, and
nothing is forbidden from the start: every route the solver meets that spells one of them counts as `again` and is
blocked, and the search goes on.  That needs no list of renamings within reach, which for hundreds of classes takes
minutes a string, so it suits a harvest of other strings of the start's own length.
`around` does the same for each string of STRINGS ("published" for the 98 published classes, or a file of strings
such as Egan's 83 of 5,906, numbered as `family_relink.family`), with every EVERY-th seed 1-cycle only (8 regions a
string by default, as issue 197 did around the other stored strings).
`pairs` re-solves the regions between two strings of STRINGS that a pairs file of issue 199 or 202
lists under FIELD ("pairs" or "family"): each unordered pair once, from the end with the smaller cover
(`region_relink.jobs`), covers of MINC to MAXC 1-cycles, the cover as the region, nothing forbidden.
`twice` frees two regions at once (issue 223): for each string of STRINGS and each pair of the seed 1-cycles that
`around` would take (every EVERY-th: 28 pairs of 8 by default), the 1-cycles of both regions of SIZE grown from them
are re-solved together, nothing forbidden.  The union is re-solved as one region: a shape that `around` does not
grow from a single seed (in practice a connected one, see docs/two_regions.md).
`--card kmtotalizer` (issue 230) encodes the budgets with the k-simplified modulo totalizer (`region.card_encoding`):
the same answers "none", with many fewer clauses on big regions; the SAT search differs, so a region can end
otherwise in time, and a route found can differ.

One line per region: `cycle` (its seed 1-cycle; `sweep` adds `start`, the first 16 hex digits of the sha256 of its
string; `around` adds `a`, `a_sha` and `every`) or `a`, `b`, `a_sha`, `b_sha`, `cover`, `broken`, `region`
(pairs) or `a`, `a_sha`, `every`, `cycle` and `cycle2` (the two seeds, in sorted order), `overlap` (1-cycles in
both regions) and `free` (in either) for `twice`; `known` (with `--known`: the first 16 hex digits of the sha256 of
its classes, sorted and joined by newlines); `card` (with `--card kmtotalizer` only); `size`, `target`, `seed`,
`novel` (MOST, or 0; `twice` lines have none); `nodes`, `budget` (letters the joins may take), `bound` (the
Lagrangian bound; the plain assignment bound when that alone is above the budget; null when the budget is below the
number of joins), `steps` (of the subgradient search), `proved` (by a bound alone, without SAT), `by` ("joins",
"assignment", "lagrange" or "sat": what decided it), `joins` (kept for SAT), `forbidden`, `expressible`, `again` (as
issue 197), `status` ("none", "time" or "found"), `found` (the strings) and `seconds`.  Workers take the seed
1-cycles (or the starts, or for `twice` the pairs of seeds) at their place modulo WORKERS; regions already in OUT are
skipped.  Every line of OUT must hold the same
settings and come from the same input as this call would give its region (the same `start`; the same `a_sha` and
`b_sha`; for pairs the same cover; the same `known`, or none; the same `card`), else the tool stops before it solves
anything.
"""
from __future__ import annotations

import argparse
import gzip
import itertools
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


class Reach:
    """The renamings and directions of `stored` strings that break at most `limit` steps of `route`, as in
    `region_novel.near`, kept as bit rows of their broken steps (a few hundred MB where near's index lists would take
    many GB: most renamings of a string of 5,905 break only 800 to 1,500 steps, as every step of one letter survives
    any renaming)."""

    def __init__(self, route: list, stored: list, P, limit: int):
        self.P, self.n = P, P.n
        self.r = np.array([P.index[p] for p in route])
        a, b = self.r[:-1], self.r[1:]
        self.texts, succ = [], []
        for s in stored:
            for u in (s, s[::-1]):
                idx = [P.index[p] for p in R.route_of(u, self.n)]
                sa = np.full(len(P.list), -1, dtype=np.int32)
                sa[idx[:-1]] = idx[1:]
                self.texts.append(u)
                succ.append(sa)
        rows, who = [], []
        if succ:
            SUCC = np.stack(succ)
            self.pis = list(itertools.permutations(range(self.n)))
            for k, pi in enumerate(self.pis):
                A = P.apply(np.argsort(pi))
                bad = SUCC[:, A[a]] != A[b][None, :]
                sel = np.nonzero(bad.sum(1) <= limit)[0]
                if sel.size:
                    rows.append(np.packbits(bad[sel], axis=1))
                    who += [(k, int(j)) for j in sel]
        self.bits = np.concatenate(rows) if rows else np.zeros((0, (len(route) + 6) // 8), dtype=np.uint8)
        self.who = who

    def forbidden(self, free: set) -> list:
        """The labelled strings whose broken steps all touch a freed 1-cycle (one entry per labelled string)."""
        mask = np.array([R.one_cycle(p) in free for p in self.P.list])
        ok = mask[self.r[:-1]] | mask[self.r[1:]]
        outside = np.packbits(~ok)
        hit = np.nonzero(~(self.bits & outside[None, :]).any(1))[0]
        out, seen = [], set()
        for i in hit:
            k, j = self.who[i]
            lab = ''.join(N.SYM[self.pis[k][int(c) - 1]] for c in self.texts[j])
            if lab not in seen:
                seen.add(lab)
                out.append(lab)
        return out


def one(route: list, free: set, target: int, seconds: float, forbid: list = (), known: set = frozenset(),
        most: int = 1, card: str = "mtotalizer") -> dict:
    info = {}
    t0 = time.time()
    status, found, m, expressible, again = N.novel(route, free, list(forbid), set(known), 4, seconds, target=target,
                                                   most=most, lagrange=True, info=info, card=card)
    strings = [R.string_of(f) for f in found]
    assert not any(N.canon(s) in known for s in strings)
    return dict(nodes=m, budget=info.get("budget"), bound=info.get("bound"), steps=info.get("steps"),
                proved=info.get("proved", False), by=info.get("by"), joins=info.get("joins"), forbidden=len(forbid),
                expressible=expressible, again=again, status="found" if strings else status, found=strings,
                seconds=round(time.time() - t0, 2))


def _known(a) -> tuple:
    """The classes to exclude and their name for the settings: those of `--known`, or with `--novel` alone the 98
    published classes (forbidden through `Reach` as well)."""
    if a.known:
        assert a.novel >= 1, "--known goes with --novel MOST"
        keys = sorted(set(FR.family(a.known)))
        return set(keys), RL.sha("\n".join(keys))
    return (set(RL.published()) if a.novel else set()), None


def _line(**fields) -> str:
    """One line of OUT; a setting that is None (no `--known`, the default `--card`) is left out, so such lines read
    as before."""
    return json.dumps({k: v for k, v in fields.items() if not (k in ("known", "card") and v is None)}) + "\n"


def _card(a):
    """The setting `card` of the lines: None for the encoding every run before issue 230 used."""
    return None if a.card == "mtotalizer" else a.card


def _done(out: str, settings: dict, key, same=lambda r: True) -> set:
    """The keys of the regions OUT already holds.  Every line must hold `settings`, and `same(line)` must be true:
    the line was computed from the input this call would use for its region."""
    done = set()
    if os.path.exists(out):
        for x in open(out):
            r = json.loads(x)
            assert {k: r.get(k) for k in settings} == settings, "OUT holds other settings"
            assert same(r), "OUT holds a region computed from other input"
            done.add(key(r))
    return done


def sweep(a) -> None:
    s = Path(a.file).read_text().split()[0]
    n = len(set(s))
    route = R.route_of(s, n)
    assert R.string_of(route) == s, "the string must spell its own order of first occurrences"
    nb = R.neighbours(n)
    known, name = _known(a)
    settings = dict(start=RL.sha(s), size=a.size, target=a.target, seed=a.seed, novel=a.novel, known=name,
                    card=_card(a))
    done = _done(a.out, settings, lambda r: r["cycle"])
    pub = RL.published() if a.novel and not a.known else []
    reach = Reach(route, pub, N.Perms(n), 14 * a.size) if pub else None
    with open(a.out, "a") as fh:
        for i, c in enumerate(sorted(nb)):
            if i % a.workers != a.worker or c in done:
                continue
            free = region_of(c, a.size, nb, a.seed)
            forbid = reach.forbidden(free) if reach else []
            row = one(route, free, a.target, a.seconds, forbid, known, a.novel or 1, a.card)
            fh.write(_line(cycle=c, **settings, **row))
            fh.flush()


def around(a) -> None:
    keys = RL.published() if a.strings == "published" else FR.family(a.strings)
    nb = R.neighbours(7)
    chosen = sorted(nb)[::a.every]
    known, name = _known(a)
    settings = dict(size=a.size, target=a.target, seed=a.seed, novel=a.novel, every=a.every, known=name,
                    card=_card(a))
    shas = [RL.sha(k) for k in keys]
    done = _done(a.out, settings, lambda r: (r["a"], r["cycle"]),
                 lambda r: 0 <= r["a"] < len(keys) and r["a_sha"] == shas[r["a"]])
    pub = RL.published() if a.novel and not a.known else []
    jobs = [(s, c) for s in range(len(keys)) for c in chosen]
    with open(a.out, "a") as fh:
        for s in range(len(keys)):
            todo = [c for j, (s2, c) in enumerate(jobs) if s2 == s and j % a.workers == a.worker and (s, c) not in done]
            if not todo:
                continue
            route = R.route_of(keys[s], 7)
            assert R.string_of(route) == keys[s], "each string must spell its own order of first occurrences"
            reach = Reach(route, pub, N.Perms(7), 14 * a.size) if pub else None
            for c in todo:
                free = region_of(c, a.size, nb, a.seed)
                forbid = reach.forbidden(free) if reach else []
                row = one(route, free, a.target, a.seconds, forbid, known, a.novel or 1, a.card)
                fh.write(_line(a=s, a_sha=RL.sha(keys[s]), cycle=c, **settings, **row))
                fh.flush()


def pairs(a) -> None:
    keys = RL.published() if a.strings == "published" else FR.family(a.strings)
    rows = [json.loads(x) for x in (gzip.open(a.pairs, "rt") if a.pairs.endswith(".gz") else open(a.pairs))]
    jobs = [c for c in RL.jobs([dict(a=r["a"], pairs=r[a.field]) for r in rows], a.maxc) if c[0] >= a.minc]
    settings = dict(target=a.target, seed=0, novel=0, card=_card(a))
    shas = [RL.sha(k) for k in keys]
    cover_of = {(s, b): (size, sorted(cover)) for size, s, b, cover, broken in jobs}

    def same(r):
        if not (0 <= r["a"] < len(keys) and 0 <= r["b"] < len(keys)):
            return False
        if (r["a_sha"], r["b_sha"]) != (shas[r["a"]], shas[r["b"]]):
            return False
        return (r["a"], r["b"]) not in cover_of or cover_of[(r["a"], r["b"])] == (r["cover"], r["region"])

    done = _done(a.out, settings, lambda r: (r["a"], r["b"]), same)
    with open(a.out, "a") as fh:
        for size, s, b, cover, broken in jobs:
            if s % a.workers != a.worker or (s, b) in done:
                continue
            route = R.route_of(keys[s], 7)
            row = one(route, set(cover), a.target, a.seconds, card=a.card)
            fh.write(_line(a=s, b=b, a_sha=RL.sha(keys[s]), b_sha=RL.sha(keys[b]), cover=size, broken=broken,
                           region=sorted(cover), size=size, **settings, **row))
            fh.flush()


def twice(a) -> None:
    keys = RL.published() if a.strings == "published" else FR.family(a.strings)
    nb = R.neighbours(7)
    chosen = sorted(nb)[::a.every]
    settings = dict(size=a.size, target=a.target, seed=a.seed, every=a.every, card=_card(a))
    shas = [RL.sha(k) for k in keys]
    done = _done(a.out, settings, lambda r: (r["a"], r["cycle"], r["cycle2"]),
                 lambda r: 0 <= r["a"] < len(keys) and r["a_sha"] == shas[r["a"]])
    jobs = [(s, c, d) for s in range(len(keys)) for c, d in itertools.combinations(chosen, 2)]
    with open(a.out, "a") as fh:
        for s in range(len(keys)):
            todo = [(c, d) for j, (s2, c, d) in enumerate(jobs)
                    if s2 == s and j % a.workers == a.worker and (s, c, d) not in done]
            if not todo:
                continue
            route = R.route_of(keys[s], 7)
            assert R.string_of(route) == keys[s], "each string must spell its own order of first occurrences"
            for c, d in todo:
                x, y = region_of(c, a.size, nb, a.seed), region_of(d, a.size, nb, a.seed)
                row = one(route, x | y, a.target, a.seconds, card=a.card)
                fh.write(_line(a=s, a_sha=shas[s], cycle=c, cycle2=d, overlap=len(x & y), free=len(x | y),
                               **settings, **row))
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
    sw.add_argument("--known")
    ar = sub.add_parser("around")
    ar.add_argument("strings")
    ar.add_argument("size", type=int)
    ar.add_argument("target", type=int)
    ar.add_argument("seconds", type=float)
    ar.add_argument("out")
    ar.add_argument("--every", type=int, default=90)
    ar.add_argument("--seed", type=int, default=1)
    ar.add_argument("--novel", type=int, default=0)
    ar.add_argument("--known")
    pa = sub.add_parser("pairs")
    pa.add_argument("strings")
    pa.add_argument("pairs")
    pa.add_argument("field", choices=["pairs", "family"])
    pa.add_argument("minc", type=int)
    pa.add_argument("maxc", type=int)
    pa.add_argument("target", type=int)
    pa.add_argument("seconds", type=float)
    pa.add_argument("out")
    tw = sub.add_parser("twice")
    tw.add_argument("strings")
    tw.add_argument("size", type=int)
    tw.add_argument("target", type=int)
    tw.add_argument("seconds", type=float)
    tw.add_argument("out")
    tw.add_argument("--every", type=int, default=90)
    tw.add_argument("--seed", type=int, default=1)
    for p in (sw, ar, pa, tw):
        p.add_argument("--worker", type=int, default=0)
        p.add_argument("--workers", type=int, default=1)
        p.add_argument("--card", choices=R.CARDS, default="mtotalizer", help="encoding of the budgets (issue 230)")
    a = ap.parse_args(argv)
    dict(sweep=sweep, around=around, pairs=pairs, twice=twice)[a.mode](a)


if __name__ == "__main__":
    main()
