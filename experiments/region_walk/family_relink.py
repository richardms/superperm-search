"""Relinking inside a family of strings (issue 202): exact re-solves of the region between two strings of one family.

Issue 199 re-solved the region between two published strings of 5,905.  Here the strings come from another family,
such as Egan's 83 strings of 5,906 (`data/known/egan_7_5906_all83.txt`).  `pairs` takes the canonical forms of the
family, numbered by the order of their sha256, and for each start A measures every other string of the family and every
published class of 5,905 (`region_relink.published`): the best renaming and direction within LIMIT broken steps of A
(`region_novel.near`) and a greedy cover of its broken steps by 1-cycles (`region_relink.greedy_cover`).  `relink`
re-solves each pair of the family within MAXC 1-cycles once, from the end with the smaller cover, and asks for any
string of at most TARGET letters within the region's reach (joins of at most 4 letters), enumerated until the solver
answers "none" (issue 197).  With TARGET below the family's length the 98 published classes are forbidden, so any
string found is a new string shorter than the family's; with TARGET equal to it the family's own classes are forbidden
too, and the strings found (at most MOST a region) are strings of that length that are neither published nor in the
family.  `--hide` leaves the end B of every pair out of the clauses and of the known classes, as a control, and
`--step K` takes only every K-th pair (smallest covers first).

    python experiments/region_walk/family_relink.py pairs FAMILY.txt WORKER WORKERS OUT.jsonl
    python experiments/region_walk/family_relink.py relink FAMILY.txt PAIRS.jsonl WORKER WORKERS MAXC TARGET SECONDS
        MOST OUT.jsonl [--hide] [--step K]

`pairs` writes one line per start: `a`, `a_sha`, `classes`, `seconds`, `family` and `published` (for each string
within LIMIT broken steps: its number `b`, the broken steps, the cover and how many renamings came within LIMIT).
`relink` writes one line per pair: `a`, `b`, their short names, `cover`, `broken`, `target`, `hide`, `region`,
`nodes`, `forbidden`, `expressible`, `again`, `status`, `found` (length, canonical form, string) and `seconds`.
Workers take the starts at their place modulo WORKERS; starts or pairs already in OUT are skipped.
"""
from __future__ import annotations

import collections
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import region_relink as RL  # noqa: E402

N, R = RL.N, RL.R


def family(path) -> list:
    """The canonical forms of the strings in a file, one class each, sorted by their sha256."""
    words = [x.strip() for x in Path(path).read_text().splitlines() if x.strip()]
    return sorted({N.canon(w) for w in words}, key=lambda k: hashlib.sha256(k.encode()).hexdigest())


def best_to(route: list, targets: list, P, limit: int = RL.LIMIT) -> list:
    """For every string of `targets` with a renaming or direction within `limit` broken steps of the route: the one
    with the smallest greedy cover (then the fewest broken steps)."""
    best, count = {}, collections.Counter()
    for idx, lab in N.near(route, targets, P, limit):
        b = targets.index(N.canon(lab))
        count[b] += 1
        cover = RL.greedy_cover([(route[i], route[i + 1]) for i in idx])
        if b not in best or (len(cover), len(idx)) < (len(best[b]["cover"]), best[b]["broken"]):
            best[b] = dict(b=b, broken=len(idx), cover=sorted(cover))
    return [dict(best[b], renamings=count[b]) for b in sorted(best)]


def pairs_of(a: int, keys: list, pub: list, P, limit: int = RL.LIMIT) -> dict:
    """Start `a` of the family against the other strings of the family and the published classes."""
    route = R.route_of(keys[a], 7)
    others = [keys[b] for b in range(len(keys)) if b != a]
    fam = best_to(route, others, P, limit)
    for p in fam:
        p["b"] = keys.index(others[p["b"]])
    return dict(family=sorted(fam, key=lambda x: x["b"]), published=best_to(route, pub, P, limit))


def relink(route: list, cand: list, keys: list, pub: list, b: int, cover: list, target: int, seconds: float,
           most: int, hide: bool = False) -> dict:
    """Re-solve the start (route) in the 1-cycles `cover`, asking for strings of at most `target` letters.  `cand` is
    `near(route, pub + (keys if target >= len(keys[b]) else []), ...)` with a limit of at least 14 broken steps per
    1-cycle of the cover."""
    P = N.Perms(7)
    free = set(cover)
    mask = np.array([R.one_cycle(p) in free for p in P.list])
    r = np.array([P.index[p] for p in route])
    ok = mask[r[:-1]] | mask[r[1:]]
    forbid = [lab for idx, lab in cand if np.all(ok[idx])]
    known = set(pub) | (set(keys) if target >= len(keys[b]) else set())
    if hide:
        forbid = [lab for lab in forbid if N.canon(lab) != keys[b]]
        known.discard(keys[b])
    t1 = time.time()
    status, found, m, expressible, again = N.novel(route, free, forbid, known, 4, seconds, target=target, most=most)
    strings = [R.string_of(f) for f in found]
    assert not any(N.canon(t) in known for t in strings)
    return dict(region=sorted(free), nodes=m, forbidden=len(forbid), expressible=expressible, again=again,
                status=status, found=[dict(length=len(t), key=N.canon(t), string=t) for t in strings],
                seconds=round(time.time() - t1, 2))


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    hide = "--hide" in argv
    argv = [x for x in argv if x != "--hide"]
    step = 1
    if "--step" in argv:
        i = argv.index("--step")
        step = int(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    keys = family(argv[1])
    pub = RL.published()
    P = N.Perms(7)
    if argv[0] == "pairs":
        worker, workers, out = int(argv[2]), int(argv[3]), argv[4]
        done = {json.loads(x)["a"] for x in open(out)} if os.path.exists(out) else set()
        for a in range(len(keys)):
            if a % workers != worker or a in done:
                continue
            t0 = time.time()
            row = pairs_of(a, keys, pub, P)
            with open(out, "a") as fh:
                fh.write(json.dumps(dict(a=a, a_sha=RL.sha(keys[a]), classes=len(keys),
                                         seconds=round(time.time() - t0, 1), **row)) + "\n")
        return
    assert argv[0] == "relink"
    pairs, worker, workers, maxc, target = argv[2], int(argv[3]), int(argv[4]), int(argv[5]), int(argv[6])
    seconds, most, out = float(argv[7]), int(argv[8]), argv[9]
    rows = {}
    for x in open(pairs):
        r = json.loads(x)
        rows[r["a"]] = r
    assert sorted(rows) == list(range(len(keys))), "the pairs file is not complete"
    jobs = RL.jobs([dict(a=a, pairs=rows[a]["family"]) for a in sorted(rows)], maxc)[::step]
    done = {(json.loads(x)["a"], json.loads(x)["b"]) for x in open(out)} if os.path.exists(out) else set()
    by_start = collections.defaultdict(list)
    for c in jobs:
        if c[1] % workers == worker and (c[1], c[2]) not in done:
            by_start[c[1]].append(c)
    with open(out, "a") as fh:
        for a in sorted(by_start, key=lambda a: min(c[0] for c in by_start[a])):
            todo = sorted(by_start[a])
            route = R.route_of(keys[a], 7)
            cand = N.near(route, pub + (keys if target >= len(keys[a]) else []), P, 14 * max(c[0] for c in todo))
            for size, _, b, cover, broken in todo:
                row = relink(route, cand, keys, pub, b, cover, target, seconds, most, hide)
                fh.write(json.dumps(dict(a=a, b=b, a_sha=RL.sha(keys[a]), b_sha=RL.sha(keys[b]), cover=size,
                                         broken=broken, target=target, hide=hide, **row)) + "\n")
                fh.flush()


if __name__ == "__main__":
    main()
