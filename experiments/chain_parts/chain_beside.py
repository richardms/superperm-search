"""A list of closed chains, each with every main path beside it, and pairs of chains with no main path (issue 112).

    python experiments/chain_parts/chain_beside.py beside CHAINS.jsonl OUT.jsonl TARGET [PART NPARTS]
                                                   [make=wide|record] [plus=P] [most=ROWS] [cap=2e5] [sat=10]
    python experiments/chain_parts/chain_beside.py again OUT.jsonl SUMMARY... [part=P nparts=N] [all=1]
    python experiments/chain_parts/chain_beside.py fit CHAINS.jsonl OUT.jsonl SUM[,SUM...]
    python experiments/chain_parts/chain_beside.py pairs FIT.jsonl OUT.jsonl [PART NPARTS] [cap=2e5] [sat=10]

CHAINS holds lines with `chain` (the text, cut at a 321 join, as `closed_chains.py classes` writes it) and
`chain_value`.

`beside` is `beside.py` for one chain at a time: a chain of value V with every main path of value TARGET - (V - 6)
that fits beside it, free or sharing one 1-cycle (TARGET 15 is the 5,905 level, 20 the 5,904 level).  The main
paths have up to ROWS_OF[K] + P rows (the rows of note section 3.8, about 2K + 2), at most `most`.  The first test
is compiled here (`first_test`, the same test as `parts.tree_problem`), so that lists of millions of main paths
are cheap; only the cases that pass it are written, and OUT.summary has one line of totals a chain.

`again` takes the chains of old OUT.summary files with their settings and runs only the main paths that share a
1-cycle with the chain (every main path with `all=1`).  It was written to replay the runs made before 25 Dec
16:00, when the compiled test counted a shared 1-cycle twice and could discard a loop hung there.
A restart matches the chain, target, path value, row limit, make and replay scope. Different settings can
cover the same path, so keep their counts separate. Use fresh output to retry with new search budgets.

`fit` lists, for every two chains whose values add up to one of SUM, the placements of the second (moved by each
of the 10,080 symmetries, its mirror image included) that share no 1-cycle with the first or exactly one.
`pairs` decides the finish of each: the two chains tied by loops with no main path.  The string would be the
closed tour cut at a join of a chain: T = V1 + V2 - 6 for a join of three letters and 5 more for one of four.
It takes each different structure once (a chain with a symmetry of its own meets the other chain in the same way
under each of its symmetries), writes OUT.summary with one line of totals for a pair of chains, and goes on from
there when it is started again.
"""
from __future__ import annotations

import collections
import json
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import beside                                                 # noqa: E402
import parts                                                  # noqa: E402
from superperm.kernel import tables                           # noqa: E402
from superperm.routes import lay                              # noqa: E402

ROWS_OF = {1: 6, 2: 8, 3: 9, 4: 10, 5: 12, 6: 12, 7: 16, 8: 18, 9: 20, 10: 22, 11: 24, 12: 26, 13: 28, 14: 30,
           15: 32, 16: 34, 17: 36, 18: 38, 19: 40}


def loop_tables():
    """-> (the seven 2-cycles through every 1-cycle, the 2-cycle every permutation leaves into)"""
    t = tables(7)
    through = [[] for _ in range(t.n_cycles)]
    for q, members in enumerate(t.tc_cycles):
        for c in members:
            through[int(c)].append(q)
    return np.array(through, np.int64), np.asarray(t.tc, np.int64)


@njit(cache=True)
def first_test(pc, pe, cm, hits_c, bar_c, through, tc, hits, bar, onp):
    """pc, pe: the 1-cycles and exits of the main path; cm, hits_c, bar_c: the chain (its 1-cycles as flags, how
    many of them every 2-cycle holds, the 2-cycles its exits lead into).  True when every vertex off the structure
    lies in a 2-cycle that can be a loop and their number is a multiple of 5.  A chain that shares a 1-cycle with
    the main path is part of the root; otherwise it is one vertex, which a loop must bring."""
    nq, nc = hits_c.shape[0], cm.shape[0]
    for q in range(nq):
        hits[q] = 0
        bar[q] = bar_c[q]
    nchain, shared = 0, False
    for c in range(nc):
        onp[c] = False
        if cm[c]:
            nchain += 1
    for c in pc:
        onp[c] = True
        if cm[c]:
            shared = True
            continue                                          # hits_c has this 1-cycle already (Codex, PR 123)
        for u in range(7):
            hits[through[c, u]] += 1
    for e in pe:
        bar[tc[e]] = True
    if (nc - len(pc) - nchain + 1) % 5:
        return False
    brought = False
    for c in range(nc):
        if onp[c] or (shared and cm[c]):
            continue
        ok = False
        for u in range(7):
            q = through[c, u]
            if bar[q]:
                continue
            if shared:
                ok = hits[q] + hits_c[q] <= 1
            else:
                ok = hits[q] <= 1 and hits_c[q] <= 1
            if ok:
                break
        if cm[c]:
            brought = brought or ok
        elif not ok:
            return False
    return shared or brought


def chain_arrays(item):
    t = tables(7)
    cyc, ex, k = item
    cm = np.zeros(t.n_cycles, np.bool_)
    cm[cyc] = True
    bar = np.zeros(len(t.tc_cycles), np.bool_)
    bar[np.unique(np.asarray(t.tc)[np.array(parts.exits_of(k))])] = True
    return cm, cm[t.tc_cycles].sum(axis=1).astype(np.int64), bar


def beside_one(text: str, K: int, most: int, make: str = "wide", cap: float = 2e5, sat: float = 10.0, check: int = 0,
               only_shared: bool = False):
    """-> (totals, lines of the cases that pass the first test).  check: the first `check` main paths are also
    put through `parts.tree_problem`, which must agree with the compiled test.  only_shared: only the main paths
    that share a 1-cycle with the chain are tested and decided (the others are counted under "main paths")."""
    joins, rows = beside.MAKES[make]
    through, tc = loop_tables()
    k0 = lay(text, 7, 0)                                      # the first item of parts.Chains(text), laid once
    items = [(np.array(sorted(k0.cycles)), np.array(sorted(parts.exits_of(k0))), k0)]
    cm, hits_c, bar_c = chain_arrays(items[0])
    found, nout, nodes = beside.free_paths(items, K, most, joins, rows, True, cap=4_000_000)
    hits, bar, onp = np.zeros(len(hits_c), np.int64), np.zeros(len(hits_c), np.bool_), np.zeros(len(cm), np.bool_)
    tot, lines = collections.Counter({"main paths": nout}), []
    for i, (route, start) in enumerate(found):
        k = lay(route, 7, start)
        touching = bool(cm[np.array(k.cycles)].sum() == 1)
        tot["sharing a 1-cycle"] += touching
        if only_shared and not touching:
            continue
        ok = first_test(np.array(k.cycles, np.int64), np.array(parts.exits_of(k), np.int64), cm, hits_c, bar_c,
                        through, tc, hits, bar, onp)
        if i < check:
            assert (parts.tree_problem(k, items if touching else [], [] if touching else items) is not None) == ok
        if not ok:
            tot["fails the first test"] += 1
            continue
        v = beside.verdict(route, start, items, cap=cap, sat=sat)
        tot[v["result"]] += 1
        lines.append(dict(chain=text, chain_start=int(items[0][2].start), route=route, start=start, value=K, **v))
    return dict(tot), lines


@njit(cache=True)
def _fits(mask_a, set_b, on1, keys, out, sums):
    n = 0
    for k in range(on1.shape[0]):
        img, h, s = on1[k], 0, np.uint64(0)
        for c in set_b:
            s += keys[img[c]]                                 # a name for the image as a set of 1-cycles
            if mask_a[img[c]]:
                h += 1
                if h > 1:
                    break
        if h <= 1:
            out[n, 0], out[n, 1], sums[n] = k, h, s
            n += 1
    return n


def fit(chains: list[dict], sums) -> tuple[int, list[dict]]:
    """-> (pairs of chains looked at, the pairs with a placement: one symmetry `k` for every different set of
    1-cycles that the second chain can take, and how many of those sets share a 1-cycle with the first)"""
    on1 = np.ascontiguousarray(parts.actions(7)[2].astype(np.int32))
    sets = [np.array(sorted(lay(d["chain"], 7, 0).cycles), np.int32) for d in chains]
    masks = np.zeros((len(chains), on1.shape[1]), np.bool_)
    for i, s in enumerate(sets):
        masks[i, s] = True
    keys = np.random.default_rng(7).integers(1, 2**63, on1.shape[1], dtype=np.int64).astype(np.uint64)
    out, names = np.zeros((on1.shape[0], 2), np.int32), np.zeros(on1.shape[0], np.uint64)
    pairs, rows = 0, []
    for a, da in enumerate(chains):
        for b, db in enumerate(chains):
            if da["chain_value"] + db["chain_value"] not in sums or (da["chain_value"], a) > (db["chain_value"], b):
                continue
            pairs += 1
            n = _fits(masks[a], sets[b], on1, keys, out, names)
            if n:
                # a chain with a symmetry of its own takes the same 1-cycles under several symmetries: once each
                first = np.sort(np.unique(names[:n], return_index=True)[1])
                rows.append(dict(a=da["chain"], b=db["chain"], va=da["chain_value"], vb=db["chain_value"],
                                 placements=len(first), touching=int((out[first, 1] == 1).sum()),
                                 k=[int(x) for x in out[first, 0]]))
    return pairs, rows


def walk_names(cycles, on1, rev, keys, which=None) -> np.ndarray:
    """a name for the image of a closed walk (its 1-cycles in order) under every symmetry, or under those of
    `which`: the sum of a key for each step from a 1-cycle to the next, so the name does not depend on where the
    walk is cut; a symmetry that reverses walks the image the other way round"""
    img = on1[:, cycles] if which is None else on1[which][:, cycles]
    nxt = np.roll(img, -1, axis=1)
    back = (rev if which is None else rev[which]).astype(bool)[:, None]
    e = np.where(back, keys[0][nxt] + keys[1][img], keys[0][img] + keys[1][nxt])
    e ^= e >> np.uint64(29)
    e *= np.uint64(0x9E3779B97F4A7C15)
    return e.sum(axis=1, dtype=np.uint64)


def decide_pairs(rows: list[dict], cap: float = 2e5, sat: float = 10.0, count_only: bool = False):
    """one (row, totals, lines of the structures that pass the first test) for each row of `fit`.

    A structure is the first chain laid from the first permutation with a walk of the second chain; two walks of
    the second that a symmetry of the first chain's walk maps to each other are one structure, and so are, for two
    copies of one chain, the two ways to call one of the copies the first.  Each structure is taken once."""
    _, rev, on1 = parts.actions(7)
    keys = np.random.default_rng(11).integers(1, 2**63, (2, on1.shape[1]), dtype=np.int64).astype(np.uint64)
    CH, first = None, {}
    for d in sorted(rows, key=lambda d: (d["b"], d["a"])):
        if d["a"] not in first:
            ka = lay(d["a"], 7, 0)
            names = walk_names(np.array(ka.cycles), on1, rev, keys)
            first[d["a"]] = (ka, names, np.nonzero(names == names[0])[0])
        ka, na, own = first[d["a"]]                           # `own`: the symmetries of the first chain's walk
        ma = np.zeros(on1.shape[1], bool)
        ma[ka.cycles] = True
        if CH is None or CH.text != d["b"]:
            CH = parts.Chains(d["b"], mirrored=True)
        sb = np.array(sorted(lay(d["b"], 7, 0).cycles))
        tot, lines, seen = collections.Counter(), [], set()
        for k in d["k"]:
            m = np.zeros(on1.shape[1], bool)
            m[on1[k][sb]] = True
            for i in CH.walks[m.tobytes()]:
                kb = CH.items[i][2]
                cb = np.array(kb.cycles)
                if len(own) > 1 or d["a"] == d["b"]:
                    name = int(walk_names(cb, on1, rev, keys, own).min())
                    if d["a"] == d["b"]:                      # the symmetries that carry the second walk to the first
                        name = min(name, int(na[walk_names(cb, on1, rev, keys) == na[0]].min()))
                    if name in seen:
                        continue
                    seen.add(name)
                tot["structures"] += 1
                tot["sharing a 1-cycle"] += int(ma[cb].sum())
                if count_only:
                    continue
                try:
                    pr = beside.problem([ka, kb])
                except ValueError:                            # both leave the shared 1-cycle from one permutation
                    tot["no structure"] += 1
                    continue
                if pr is None:
                    tot["fails the first test"] += 1
                    continue
                hm, use, on = pr
                res, chosen, tool, steps = parts.decide(hm, on, cap, sat)
                tot[res] += 1
                line = dict(a=d["a"], b=d["b"], va=d["va"], vb=d["vb"], k=int(k), b_item=int(i),
                            b_start=int(kb.start), shared=int(ma[cb].sum()), result=res, tool=tool,
                            steps=int(steps))
                if res == "works":
                    line["loops"] = sorted(int(use[o]) for o in chosen)
                lines.append(line)
        yield d, dict(tot), lines


def pending_replays(todo, completed, part, nparts, only_shared):
    """Keep the original shard assignment even on restart and run each requested setting once."""
    def key(d):
        return d["chain"], d["T"], d["K"], d["mmax"], d.get("make") or "wide"

    done = set()
    for d in completed:
        # Older replay summaries omit the scope. Check coverage from the actual verdict counts.
        if d.get("only_shared", only_shared) != only_shared:
            continue
        t = d["totals"]
        tested = sum(t.get(k, 0) for k in ("fails the first test", "dead", "open", "works"))
        expected = t.get("sharing a 1-cycle", 0) if only_shared else t["main paths"]
        if tested == expected:
            done.add(key(d))
    for i, d in enumerate(todo):
        job = key(d)
        if i % nparts == part and job not in done:
            done.add(job)
            yield d


if __name__ == "__main__":
    mode = sys.argv[1]
    args = [a for a in sys.argv[2:] if "=" not in a]
    opt = dict(a.split("=") for a in sys.argv[2:] if "=" in a)
    cap, sat = float(opt.get("cap", 2e5)), float(opt.get("sat", 10))
    if mode == "beside":
        cat, out, target = args[0], args[1], int(args[2])
        part, nparts = (int(args[3]), int(args[4])) if len(args) > 4 else (0, 1)
        make, plus, most = opt.get("make", "wide"), int(opt.get("plus", 0)), int(opt.get("most", 40))
        if nparts > 1:
            out = out.replace(".jsonl", "_s%d.jsonl" % part)
        done = set()
        if Path(out + ".summary").exists():
            done = {json.loads(x)["chain"] for x in open(out + ".summary")}
        chains = sorted((json.loads(x) for x in open(cat)), key=lambda d: (-d["chain_value"], d["chain"]))
        for i, d in enumerate(chains):
            K = target - (d["chain_value"] - 6)
            if i % nparts != part or d["chain"] in done or K not in ROWS_OF:
                continue
            t0, mm = time.time(), min(most, ROWS_OF[K] + plus)
            tot, lines = beside_one(d["chain"], K, mm, make, cap, sat)
            with open(out, "a") as fh:
                for line in lines:
                    if line["result"] == "works":
                        print("WORKS", json.dumps(line), flush=True)
                    fh.write(json.dumps(dict(line, T=target, make=make)) + "\n")
            line = dict(chain=d["chain"], chain_value=d["chain_value"], K=K, mmax=mm, T=target, make=make, totals=tot,
                        seconds=round(time.time() - t0, 1))
            with open(out + ".summary", "a") as fh:
                fh.write(json.dumps(line) + "\n")
            print(json.dumps(line), flush=True)
    elif mode == "again":                                     # the chains of old summaries, with their settings
        out, part, nparts = args[0], int(opt.get("part", 0)), int(opt.get("nparts", 1))
        if nparts > 1:
            out = out.replace(".jsonl", "_s%d.jsonl" % part)
        todo = [json.loads(x) for f in args[1:] for x in open(f)]
        summary = Path(out + ".summary")
        completed = map(json.loads, summary.read_text().splitlines()) if summary.exists() else ()
        only_shared = opt.get("all") != "1"
        for d in pending_replays(todo, completed, part, nparts, only_shared):
            t0, make = time.time(), d.get("make") or "wide"
            tot, lines = beside_one(d["chain"], d["K"], d["mmax"], make, cap, sat, only_shared=only_shared)
            assert tot["main paths"] == d["totals"]["main paths"], (d["chain"], tot, d["totals"])
            with open(out, "a") as fh:
                for line in lines:
                    if line["result"] == "works":
                        print("WORKS", json.dumps(line), flush=True)
                    row = dict(line, T=d["T"], make=make, mmax=d["mmax"], only_shared=only_shared)
                    fh.write(json.dumps(row) + "\n")
            with open(out + ".summary", "a") as fh:
                fh.write(json.dumps(dict(chain=d["chain"], chain_value=d["chain_value"], K=d["K"], mmax=d["mmax"],
                                         T=d["T"], make=make, only_shared=only_shared,
                                         totals=tot, before=d["totals"],
                                         seconds=round(time.time() - t0, 1))) + "\n")
    elif mode == "fit":
        chains = [json.loads(x) for x in open(args[0])]
        pairs, rows = fit(chains, [int(x) for x in args[2].split(",")])
        with open(args[1], "w") as fh:
            for d in rows:
                fh.write(json.dumps(d) + "\n")
        print(pairs, "pairs of chains,", len(rows), "with a placement,", sum(d["placements"] for d in rows),
              "placements")
    else:
        out = args[1]
        part, nparts = (int(args[2]), int(args[3])) if len(args) > 3 else (0, 1)
        if nparts > 1:
            out = out.replace(".jsonl", "_s%d.jsonl" % part)
        rows = sorted((json.loads(x) for x in open(args[0])), key=lambda d: (d["b"], d["a"]))
        done = set()
        if Path(out + ".summary").exists():
            done = {(d["a"], d["b"]) for d in map(json.loads, open(out + ".summary"))}
        rows = [d for i, d in enumerate(rows) if i % nparts == part and (d["a"], d["b"]) not in done]
        for d, tot, lines in decide_pairs(rows, cap, sat):
            with open(out, "a") as fh:
                for line in lines:
                    if line["result"] == "works":
                        print("WORKS", json.dumps(line), flush=True)
                    fh.write(json.dumps(line) + "\n")
            with open(out + ".summary", "a") as fh:
                fh.write(json.dumps(dict(a=d["a"], b=d["b"], va=d["va"], vb=d["vb"], placements=d["placements"],
                                         totals=tot)) + "\n")
        total = collections.Counter()
        for d in map(json.loads, open(out + ".summary")):
            total.update(d["totals"])
        print(dict(total))
