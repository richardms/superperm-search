"""A mirror-symmetric interleaved pair on a palindrome (issue 117): the first strings at n = 7 that are no trees.

    python experiments/crossed_loops/cross_mirror.py IN.jsonl OUT.jsonl CAP SEEDS BARS [PART NPARTS] [values=12,17]
                                                     [wider]

IN: palindromes (lines with "route", "rows", "value").  For each, every 2-cycle A with exactly two 1-cycles on the
main path whose mirror image A' shares no new 1-cycle with it, such that the two leave the path alternately (then
they are one walk with it) and bring every stranded 1-cycle between them.  T = value - 12: value 12 is the 5,908
level, 17 the 5,907 level, 22 the 5,906 level.  The rest is finished in mirror pairs with the search of
`experiments/mirror_finish` (CAP steps, SEEDS orders, BARS symbols barred from hopping as in `chain_verdicts.py`;
with BARS = 0 a "dead" means that the case has no mirror-symmetric finish at all).  One line for every case that
passes the first test; a string that comes out is checked by the evaluator.

Two loops that are each their own mirror image cannot alternate, so the pair is always a loop and its image.

wider   A may have fewer than two 1-cycles on the main path: it brings four chosen 1-cycles and its other meetings
        are 1-cycles that ordinary loops bring (`wider_cases`).  The walk then depends on the whole cover, so every
        cover that the search finds is walked; one that is no single walk is tried again in the next of the SEEDS
        orders, and "cover, not one walk" says only that the covers found were none.
"""
from __future__ import annotations

import itertools
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
for p in (HERE.parents[1], HERE, HERE.parent / "chain_parts", HERE.parent / "mirror_finish"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import chain_verdicts as cv                                   # noqa: E402
import crossed                                                # noqa: E402
import parts                                                  # noqa: E402
from mirror import search_pairs, setup                        # noqa: E402
from superperm.evaluator import is_superpermutation           # noqa: E402
from superperm.kernel import tables                           # noqa: E402

t = tables(7)
LO = int(min(int(x[0]) for x in t.tc_names))


def pair_cases(D):
    """(A, its image, problem) for every loop A that meets the path twice and is an interleaved pair with its
    mirror image; "not one walk", "count" or "first" in place of the problem when the case stops there"""
    s2, kR, pair, count = D["sq"], D["L"], D["pair"], D["pairs"]
    R = np.zeros(t.n_cycles, bool)
    R[kR.cycles] = True
    ex = np.array(parts.exits_of(kR))
    barred = np.zeros(len(t.tc_cycles), bool)
    barred[t.tc[ex]] = True
    hits = R[t.tc_cycles].sum(axis=1)
    thr = crossed.through(7)
    alive = ((hits[thr] <= 1) & ~barred[thr]).any(axis=1)
    S = np.flatnonzero(~R & ~alive)
    if len(S) > 8:
        return
    base = t.w1.copy()
    base[kR.exits2] = t.w2[kR.exits2]
    for a, b in kR.joins.items():
        base[a] = b
    want = 7 * (len(kR.cycles) + 8)
    for q in np.flatnonzero((hits == 2) & ~barred):
        q2 = int(s2[q])
        if q2 <= q:
            continue
        mem, mem2 = t.tc_cycles[q], t.tc_cycles[q2]
        new, new2 = mem[~R[mem]], mem2[~R[mem2]]
        if np.isin(new, new2).any():
            continue
        both = set(new.tolist()) | set(new2.tolist())
        if not set(S.tolist()) <= both:
            continue
        nxt = base.copy()
        nxt[t.tc_exits[q]] = t.w2[t.tc_exits[q]]
        nxt[t.tc_exits[q2]] = t.w2[t.tc_exits[q2]]
        cur, steps = kR.start, 1
        while cur != kR.end and steps <= want:
            cur = int(nxt[cur])
            steps += 1
        if not (cur == kR.end and steps == want):
            yield int(q), q2, "not one walk"
            continue
        on = np.zeros(count, bool)
        on[pair[R]] = True
        on[pair[new]] = True
        on[pair[new2]] = True
        forb = barred.copy()
        forb[q] = forb[q2] = True
        rows = pair[t.tc_cycles]
        srt = np.sort(rows, axis=1)
        ok = (srt[:, 1:] != srt[:, :-1]).all(axis=1) & ~forb & (s2 > np.arange(len(s2))) & (on[rows].sum(axis=1) <= 1)
        use = np.flatnonzero(ok)
        cover = np.zeros(count, bool)
        cover[rows[use].ravel()] = True
        if (count - int(on.sum())) % 5:
            yield int(q), q2, "count"
        elif not cover[~on].all():
            yield int(q), q2, "first"
        else:
            yield int(q), q2, (rows[use].astype(np.int32), use, on)


def wider_cases(D):
    """(A, its image, the four new 1-cycles of A, problem) for every 2-cycle A with at most two 1-cycles on the
    path that is not its own mirror image, and every choice of four of its other 1-cycles as new that shares none
    with its mirror image and holds, with it, every stranded 1-cycle; "count" or "first" in place of the problem"""
    sr, s2, kR, pair, count = D["sr"], D["sq"], D["L"], D["pair"], D["pairs"]
    R = np.zeros(t.n_cycles, bool)
    R[kR.cycles] = True
    ex = np.array(parts.exits_of(kR))
    barred = np.zeros(len(t.tc_cycles), bool)
    barred[t.tc[ex]] = True
    hits = R[t.tc_cycles].sum(axis=1)
    thr = crossed.through(7)
    alive = ((hits[thr] <= 1) & ~barred[thr]).any(axis=1)
    S = set(int(c) for c in np.flatnonzero(~R & ~alive))
    if len(S) > 8:
        return
    rows = pair[t.tc_cycles]
    srt = np.sort(rows, axis=1)
    usable = (srt[:, 1:] != srt[:, :-1]).all(axis=1) & ~barred & (s2 > np.arange(len(s2)))
    on0 = np.zeros(count, bool)
    on0[pair[R]] = True
    for q in np.flatnonzero((hits <= 2) & ~barred):
        q2 = int(s2[q])
        if q2 <= q:
            continue
        off = [int(c) for c in t.tc_cycles[q] if not R[c]]
        for new in itertools.combinations(off, 4):
            image = set(int(sr[c]) for c in new)
            if image & set(new) or not S <= (image | set(new)):
                continue
            on = on0.copy()
            on[pair[list(new)]] = True
            ok = usable & (on[rows].sum(axis=1) <= 1)
            ok[[q, q2]] = False
            use = np.flatnonzero(ok)
            cover = np.zeros(count, bool)
            cover[rows[use].ravel()] = True
            if (count - int(on.sum())) % 5:
                yield int(q), q2, new, "count"
            elif not cover[~on].all():
                yield int(q), q2, new, "first"
            else:
                yield int(q), q2, new, (rows[use].astype(np.int32), use, on)


if __name__ == "__main__":
    inp, outp, cap, seeds, bars = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
    opt = dict(a.split("=") for a in sys.argv[6:] if "=" in a)
    wide = "wider" in sys.argv[6:]
    rest = [a for a in sys.argv[6:] if "=" not in a and a != "wider"]
    part, nparts = (int(rest[0]), int(rest[1])) if rest else (0, 1)
    values = set(int(v) for v in opt["values"].split(",")) if "values" in opt else None
    tot, t0 = {}, time.time()
    routes = {}
    for x in open(inp):
        r = json.loads(x)
        if values is None or r["value"] in values:
            routes[r["route"]] = (r["rows"], r["value"])
    todo = sorted(routes, key=lambda s: (routes[s][0], s))
    with open(outp, "a") as fh:
        for i, text in enumerate(todo):
            if i % nparts != part:
                continue
            D, why = setup(text)
            if D is None:
                tot["no symmetry"] = tot.get("no symmetry", 0) + 1
                continue
            tot["palindromes"] = tot.get("palindromes", 0) + 1
            had = False
            cases = wider_cases(D) if wide else ((q, q2, None, pr) for q, q2, pr in pair_cases(D))
            for q, q2, new, pr in cases:
                had = True
                if isinstance(pr, str):
                    tot[pr] = tot.get(pr, 0) + 1
                    continue
                hm, use, on = pr
                hop = np.array([int(t.tc_names[u][0]) - LO for u in use])
                for fam in cv.families(D, bars):
                    barred = set(fam) | {int(D["relabel"][z]) - 1 for z in fam}
                    keep = ~np.isin(hop, list(barred))
                    res, steps, covers, w, loops = "open", 0, 0, None, None
                    for seed in range(seeds):
                        got, ch, nd = search_pairs(hm[keep], on, int(cap), seed)
                        steps += int(nd)
                        if got == "dead":
                            res = "dead" if not covers else res
                            break
                        if got == "works":
                            covers += 1
                            loops = parts.lift(use[keep], D["sq"], ch) + [q, q2]
                            w = parts.build(text, [], loops)
                            if w and is_superpermutation(w, 7):
                                res = "works"
                                break
                            res, w = "cover, not one walk", None
                            if not wide:                      # there the walk does not depend on the cover
                                break
                    line = dict(route=text, rows=routes[text][0], value=routes[text][1], T=routes[text][1] - 12,
                                loops_met_twice=[q, q2], barred=list(fam), result=res, steps=steps)
                    if wide:
                        line.update(new=list(new), covers=covers)
                    if res == "works":
                        line.update(loops=loops, length=len(w), string=w)
                        print("WORKS", len(w), text, q, q2, new, fam, flush=True)
                    tot[res] = tot.get(res, 0) + 1
                    fh.write(json.dumps(line) + "\n")
                    fh.flush()
                    if res == "works":
                        break
            tot["with a pair"] = tot.get("with a pair", 0) + had
    print("done", dict(sorted(tot.items())), f"{time.time() - t0:.0f} s", flush=True)
