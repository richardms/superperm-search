"""Path relinking (issue 199): exact re-solves of the region between two published strings of 5,905.

The repository knows 98 published classes of 5,905: `data/cross_finish/every_finish_5905.jsonl` (issue 73) holds the
main path and finish of each.  For two of them, A and B, `pairs` tries every renaming and both directions of B
(`region_novel.near`, at most LIMIT broken steps of A) and covers the steps of A that each breaks by 1-cycles
(greedily); the smallest cover is kept.  A region re-solve of A that frees those 1-cycles can reach B (the cover
condition), and keeps every other step of A.  `relink` re-solves A in that region with all 98 classes forbidden and
enumerates it until the solver answers "none" (the search of issue 197), so every string it returns is a string of at
most 5,905 letters between A and B that is not published, and "none" proves there is none within the region's reach
(joins of at most 4 letters).

    python experiments/region_walk/region_relink.py pairs WORKER WORKERS OUT.jsonl
    python experiments/region_walk/region_relink.py relink PAIRS.jsonl WORKER WORKERS MAXC SECONDS OUT.jsonl
    python experiments/region_walk/region_relink.py control PAIRS.jsonl MAXC STEP SECONDS OUT.jsonl
    python experiments/region_walk/region_relink.py sample PAIRS.jsonl LO HI WORKER WORKERS SECONDS OUT.jsonl

The classes are numbered by the order of the sha256 of their canonical forms, and each start A is its canonical
form.  `pairs` writes one line per start: `a`, its short name `a_sha`, and for every other class `b`, the broken
steps and the cover of its best renaming (and how many renamings came within LIMIT).  `relink` takes each unordered
pair once, from the end with the smaller cover (ties: the lower number), for covers of at most MAXC 1-cycles, and
writes one line per pair: `a`, `b`, the cover size, the region, `nodes`, `forbidden` (published labelled strings
the region can express), `again`, `status`, `found` (length, canonical form, string) and `seconds`.  Workers take
the starts at their place modulo WORKERS; pairs already in OUT are skipped.  `control` takes every STEP-th of those
pairs and re-solves it with B left out of the clauses and of the known classes: B must come back.  `sample` takes,
for every two structures of issue 77 (classes with the same walked 2-cycles), the closest pair with a cover from LO
to HI (`chosen`), workers by their place modulo WORKERS.
"""
from __future__ import annotations

import collections
import functools
import gzip
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))
import region_novel as N  # noqa: E402

R = N.R
LIMIT = 560


def sha(key: str) -> str:
    """A short name for a class: the first 16 hex digits of the sha256 of its canonical form."""
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def published(root: Path = ROOT) -> list:
    """The canonical forms of the 98 published classes of 5,905, sorted by their sha256, each rebuilt from its main
    path and finish and checked against its name (once in a run)."""
    return list(_published(root))


@functools.lru_cache(maxsize=None)
def _published(root: Path) -> tuple:
    from superperm.routes import build_string

    out = {}
    for line in (root / "data" / "cross_finish" / "every_finish_5905.jsonl").read_text().splitlines():
        r = json.loads(line)
        fins = json.loads(r["finishes"]) if isinstance(r["finishes"], str) else r["finishes"]
        for loops, fp in zip(fins, r["strings"]):
            w = build_string(r["route"], sorted(loops))
            assert len(w) == 5905 and sha(N.canon(w)) == fp
            out.setdefault(fp, N.canon(w))
    keys = sorted(out.values(), key=lambda k: hashlib.sha256(k.encode()).hexdigest())
    assert len(keys) == 98
    return tuple(keys)


def greedy_cover(steps: list) -> list:
    """1-cycles that together touch every step, taken greedily: each time the one at the end of most steps left."""
    left, cover = set(range(len(steps))), []
    while left:
        count = collections.Counter(R.one_cycle(p) for i in left for p in steps[i])
        c = count.most_common(1)[0][0]
        cover.append(c)
        left = {i for i in left if c not in (R.one_cycle(steps[i][0]), R.one_cycle(steps[i][1]))}
    return cover


def pairs_of(a: int, keys: list, P, limit: int = LIMIT) -> list:
    """For start `a`, every other class with its best renaming: broken steps, cover, renamings within the limit."""
    route = R.route_of(keys[a], 7)
    others = [keys[b] for b in range(len(keys)) if b != a]
    best, count = {}, collections.Counter()
    for idx, lab in N.near(route, others, P, limit):
        b = keys.index(N.canon(lab))
        count[b] += 1
        cover = greedy_cover([(route[i], route[i + 1]) for i in idx])
        if b not in best or (len(cover), len(idx)) < (len(best[b]["cover"]), best[b]["broken"]):
            best[b] = dict(b=b, broken=len(idx), cover=sorted(cover))
    return [dict(best[b], renamings=count[b]) for b in sorted(best)]


def jobs(rows: list, maxc: int) -> list:
    """Each unordered pair once, from the end with the smaller cover (ties: lower number), covers of at most maxc:
    [(cover size, a, b, cover, broken)], smallest first."""
    best = {}
    for r in rows:
        for p in r["pairs"]:
            key = (min(r["a"], p["b"]), max(r["a"], p["b"]))
            cand = (len(p["cover"]), r["a"], p["b"], p["cover"], p["broken"])
            if key not in best or cand < best[key]:
                best[key] = cand
    return sorted(c for c in best.values() if c[0] <= maxc)


def structures(keys: list, root: Path = ROOT) -> list:
    """The structure of each class: its class of the same walked 2-cycles in `data/structure_census` (issue 77)."""
    same = {}
    for line in gzip.open(root / "data" / "structure_census" / "strings.jsonl.gz", "rt"):
        r = json.loads(line)
        if r["length"] == 5905:
            same[r["sha"]] = r["same"]
    return [same[sha(k)] for k in keys]


def chosen(rows: list, lo: int, hi: int, struct: list) -> list:
    """For every two structures, the pair between them with the smallest cover from lo to hi (ties: lower numbers)."""
    best = {}
    for c in jobs(rows, hi):
        key = tuple(sorted((struct[c[1]], struct[c[2]])))
        if c[0] >= lo and key not in best:
            best[key] = c
    return sorted(best.values())


def relink(route: list, cand: list, keys: list, b: int, cover: list, seconds: float, hide: bool = False) -> dict:
    """Re-solve the start (route) in the 1-cycles `cover` with every published class forbidden; `cand` is
    `near(route, keys, ...)` with a limit of at least 14 broken steps per 1-cycle of the cover.  With `hide`, class
    `b` is left out of the clauses and of the known classes (a control: it must come back)."""
    P = N.Perms(7)
    free = set(cover)
    mask = np.array([R.one_cycle(p) in free for p in P.list])
    r = np.array([P.index[p] for p in route])
    ra, rb = r[:-1], r[1:]
    forbid = [lab for idx, lab in cand if np.all(mask[ra[idx]] | mask[rb[idx]])]
    assert any(N.canon(lab) == keys[b] for lab in forbid), "the region does not reach b"
    known = set(keys)
    if hide:
        forbid = [lab for lab in forbid if N.canon(lab) != keys[b]]
        known.discard(keys[b])
    t1 = time.time()
    status, found, m, expressible, again = N.novel(route, free, forbid, known, 4, seconds, most=50)
    strings = [R.string_of(f) for f in found]
    assert not any(N.canon(t) in known for t in strings)
    return dict(region=sorted(free), nodes=m, forbidden=len(forbid), expressible=expressible, again=again,
                status=status, found=[dict(length=len(t), key=N.canon(t), string=t) for t in strings],
                seconds=round(time.time() - t1, 2))


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    keys = published()
    P = N.Perms(7)
    if argv[0] == "pairs":
        worker, workers, out = int(argv[1]), int(argv[2]), argv[3]
        done = {json.loads(x)["a"] for x in open(out)} if os.path.exists(out) else set()
        for a in range(len(keys)):
            if a % workers != worker or a in done:
                continue
            t0 = time.time()
            ps = pairs_of(a, keys, P)
            with open(out, "a") as fh:
                fh.write(json.dumps(dict(a=a, a_sha=sha(keys[a]), seconds=round(time.time() - t0, 1), pairs=ps)) + "\n")
        return
    if argv[0] == "control":
        pairs, maxc, step, seconds, out = argv[1], int(argv[2]), int(argv[3]), float(argv[4]), argv[5]
        rows = [json.loads(x) for x in open(pairs)]
        assert sorted(r["a"] for r in rows) == list(range(len(keys))), "the pairs file is not complete"
        done = {(json.loads(x)["a"], json.loads(x)["b"]) for x in open(out)} if os.path.exists(out) else set()
        with open(out, "a") as fh:
            for size, a, b, cover, broken in jobs(rows, maxc)[::step]:
                if (a, b) in done:
                    continue
                route = R.route_of(keys[a], 7)
                row = relink(route, N.near(route, keys, P, 14 * size), keys, b, cover, seconds, hide=True)
                back = any(f["key"] == keys[b] for f in row["found"])
                fh.write(json.dumps(dict(a=a, b=b, a_sha=sha(keys[a]), b_sha=sha(keys[b]), cover=size, broken=broken,
                                         came_back=back, **row)) + "\n")
                fh.flush()
        return
    if argv[0] == "sample":
        pairs, lo, hi, worker, workers, seconds, out = argv[1], *map(int, argv[2:6]), float(argv[6]), argv[7]
        rows = [json.loads(x) for x in open(pairs)]
        assert sorted(r["a"] for r in rows) == list(range(len(keys))), "the pairs file is not complete"
        mine = [c for i, c in enumerate(chosen(rows, lo, hi, structures(keys))) if i % workers == worker]
    else:
        assert argv[0] == "relink"
        pairs, worker, workers, maxc, seconds, out = argv[1], int(argv[2]), int(argv[3]), int(argv[4]), \
            float(argv[5]), argv[6]
        rows = [json.loads(x) for x in open(pairs)]
        assert sorted(r["a"] for r in rows) == list(range(len(keys))), "the pairs file is not complete"
        mine = [j for j in jobs(rows, maxc) if j[1] % workers == worker]
    done = set()
    if os.path.exists(out):
        done = {(json.loads(x)["a"], json.loads(x)["b"]) for x in open(out)}
    by_start = collections.defaultdict(list)
    for c in mine:
        by_start[c[1]].append(c)
    with open(out, "a") as fh:
        for a in sorted(by_start, key=lambda a: min(c[0] for c in by_start[a])):
            todo = [c for c in by_start[a] if (c[1], c[2]) not in done]
            if not todo:
                continue
            route = R.route_of(keys[a], 7)
            cand = N.near(route, keys, P, 2 * max(c[0] for c in todo) * 7)
            for size, _, b, cover, broken in sorted(todo):
                row = relink(route, cand, keys, b, cover, seconds)
                fh.write(json.dumps(dict(a=a, b=b, a_sha=sha(keys[a]), b_sha=sha(keys[b]), cover=size, broken=broken,
                                         **row)) + "\n")
                fh.flush()


if __name__ == "__main__":
    main()
