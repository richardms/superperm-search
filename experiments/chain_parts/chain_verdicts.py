"""Verdicts for main paths with closed chains beside them (issue 112).

    python experiments/chain_parts/chain_verdicts.py one touch|float CHAIN OUT.jsonl CAP SAT_SECONDS IN.jsonl...
    python experiments/chain_parts/chain_verdicts.py pairs OUT.jsonl CAP SEEDS TARGETS MOST BARS IN.jsonl...
                                                           [chains=TEXT[,TEXT]]
    python experiments/chain_parts/chain_verdicts.py harvest OUT.jsonl CAP SEEDS TARGETS MOST BARS IN.jsonl...
    python experiments/chain_parts/chain_verdicts.py any OUT.jsonl CAP SAT_SECONDS PAIRS_OUT.jsonl...

IN: lines with "route", "rows", "value" (of `pal_chain.py`, or any list of main paths).

one     every placement of ONE closed chain beside the main path, any finish: the search of `settle` up to CAP
        steps, then the SAT finisher.
pairs   the main path must be a palindrome.  Every choice of at most MOST mirror pairs of chains (the 16-row chain
        `4666`x4 adds 2 a chain, a whole 3-cycle takes 1) that brings the total to one of TARGETS (10,15,20),
        finished with loops in mirror pairs.  BARS as in the mirror finisher: 0 no symbol barred from hopping (every
        mirror-symmetric finish), 1 one symbol that the mirror map keeps, 2 two symbols.  "dead" with BARS above 0
        holds inside that family only.  `chains=` puts one or two other closed chains in place of those two (a
        chain of value V adds V - 6; the second chain of a pair is a placement of the chain or of its mirror image).
harvest as pairs, but every one of the SEEDS search orders is tried and every different string is written.
any     the cases of a `pairs` run for ANY finish, symmetric or not. Ambiguous starts in the pairs file
        are [start, orientation], where 0 is the given chain and 1 its mirror image.

A case that works is built as a string and checked; the line then carries the loops and the string.
"""
from __future__ import annotations

import collections
import itertools
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
for p in (HERE.parents[1], HERE, HERE.parent / "mirror_finish"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import parts                                                  # noqa: E402
from mirror import kept_symbols, search_pairs, setup          # noqa: E402
from superperm.kernel import tables                           # noqa: E402
from superperm.routes import lay                              # noqa: E402



def read_routes(files) -> dict:
    routes = {}
    for f in files:
        for x in open(f):
            r = json.loads(x)
            routes[r["route"]] = (r["rows"], r["value"])
    return routes


def one(mode: str, textC: str, out: str, cap: float, sat: float, files) -> dict:
    CH = parts.Chains(textC)
    routes = read_routes(files)
    tot = collections.Counter()
    with open(out, "a") as fh:
        for text in sorted(routes, key=lambda s: (routes[s][0], s)):
            kM = lay(text, 7, 0)
            T = routes[text][1] + CH.value - 6
            for i in (parts.touching if mode == "touch" else parts.floating)(kM, CH):
                tot["placements"] += 1
                item = CH.items[i]
                pr = parts.tree_problem(kM, [item] if mode == "touch" else [], [item] if mode == "float" else [])
                if pr is None:
                    tot["fail the first test"] += 1
                    continue
                hm, use, on = pr
                res, chosen, tool, steps = parts.decide(hm, on, cap, sat)
                tot[f"T {T} {res}"] += 1
                line = dict(route=text, rows=routes[text][0], value=routes[text][1], T=T,
                            chains=[[textC, int(item[2].start), mode]], result=res, tool=tool, steps=steps)
                if res == "works":
                    loops = sorted(int(use[o]) for o in chosen)
                    w = parts.build(text, [item[2]], loops)
                    line.update(loops=loops, length=len(w) if w else None, string=w)
                    print("WORKS", text, T, line["length"], flush=True)
                fh.write(json.dumps(line) + "\n")
                fh.flush()
            tot["main paths"] += 1
    return dict(tot)


def families(D, bars: int):
    """the sets of symbols barred from hopping, as `experiments/mirror_finish/finish.cases`"""
    kept, rel = kept_symbols(D), D["relabel"]
    if bars == 0:
        return [()]
    if bars == 1:
        return [(z,) for z in kept]
    swapped = sorted({tuple(sorted((i, int(rel[i]) - 1))) for i in range(len(rel)) if rel[i] != str(i + 1)})
    return list(itertools.combinations(kept, 2)) + swapped


def pair_cases(D, K: int, targets, most: int, chains):
    """every choice of mirror pairs of chains beside the palindrome that reaches a target: (T, chosen, problem)"""
    t = D["t"]
    kR, s1, s2 = D["L"], D["sr"], D["sq"]
    R = np.zeros(t.n_cycles, bool)
    R[kR.cycles] = True
    is_exit = np.zeros(t.n_perms, bool)
    is_exit[parts.exits_of(kR)] = True
    CA, CB = chains if len(chains) == 2 else (chains[0], None)
    ga, gb = CA.value - 6, (CB.value - 6 if CB is not None else 0)       # what one chain adds to the total
    combos = [(i, j) for i in range(most + 1) for j in range(most + 1 if CB is not None else 1)
              if 0 < i + j <= most and K + 2 * i * ga + 2 * j * gb in targets]
    if not combos:
        return
    pa = parts.chain_pairs(CA, R, is_exit, s1, s2) if any(i for i, j in combos) else []
    pb = parts.chain_pairs(CB, R, is_exit, s1, s2) if any(j for i, j in combos) else []
    for i, j in combos:
        T = K + 2 * i * ga + 2 * j * gb
        for sa in itertools.combinations(pa, i):
            for sb in itertools.combinations(pb, j):
                chosen = list(sa) + list(sb)
                pr = parts.pair_problem(kR, s1, s2, chosen)
                if pr is not None:
                    yield T, chosen, pr


def describe(chosen) -> list:
    return [[ch.text, ch.reference(a), ch.reference(b), kind] for ch, a, b, kind in chosen]


def pairs(out: str, cap: float, seeds: int, targets, most: int, bars: int, files, harvest: bool = False,
          chain_texts=("4666466646664666", "66666")) -> dict:
    """harvest: do not stop at the first finish of a case; try every seed and write every different string.
    chain_texts: one or two closed chains in place of those two (the second placement of a pair may be a
    placement of the chain's mirror image)."""
    t = tables(7)
    chains = tuple(parts.Chains(x, mirrored=True) for x in chain_texts)
    lo = int(min(int(x[0]) for x in t.tc_names))
    routes = read_routes(files)
    tot = collections.Counter()
    with open(out, "a") as fh:
        for text in sorted(routes, key=lambda s: (routes[s][0], s)):
            D, why = setup(text)
            if D is None:
                tot["not a usable palindrome"] += 1
                continue
            tot["palindromes"] += 1
            for T, chosen, pr in pair_cases(D, routes[text][1], targets, most, chains):
                tot[f"T {T} fit"] += 1
                if isinstance(pr, str):
                    tot[f"T {T} fail the first test"] += 1
                    continue
                hm, use, on = pr
                hop = np.array([int(t.tc_names[q][0]) - lo for q in use])
                for fam in families(D, bars):
                    barred = set(fam) | {int(D["relabel"][z]) - 1 for z in fam}
                    keep = ~np.isin(hop, list(barred))
                    res, steps, seen = "open", 0, set()
                    line = dict(route=text, rows=routes[text][0], value=routes[text][1], T=T, chains=describe(chosen),
                                barred=list(fam), tool="pairs")
                    for seed in range(seeds):
                        got, ch, nd = search_pairs(hm[keep], on, int(cap), seed)
                        steps += int(nd)
                        if got == "works":
                            res = got
                            loops = parts.lift(use[keep], D["sq"], ch)
                            if tuple(loops) not in seen:
                                seen.add(tuple(loops))
                                w = parts.build(text, [c[0].items[c[q]][2] for c in chosen for q in (1, 2)], loops)
                                tot[f"T {T} strings"] += 1
                                print("WORKS", text, T, fam, len(w) if w else None, flush=True)
                                fh.write(json.dumps(dict(line, result=got, steps=int(nd), seed=seed, loops=loops,
                                                         length=len(w) if w else None, string=w)) + "\n")
                                fh.flush()
                            if not harvest:
                                break
                        elif got == "dead":
                            res = got
                            break
                    tot[f"T {T} {res}"] += 1
                    if res != "works":
                        fh.write(json.dumps(dict(line, result=res, steps=steps)) + "\n")
                        fh.flush()
    return dict(tot)


def any_finish(out: str, cap: float, sat: float, files) -> dict:
    by_text = {}
    tot = collections.Counter()
    seen = set()
    with open(out, "a") as fh:
        for f in files:
            for x in open(f):
                r = json.loads(x)
                key = (r["route"], json.dumps(r["chains"]))
                if key in seen:
                    continue
                seen.add(key)
                kM = lay(r["route"], 7, 0)
                touch, floats, walks = [], [], []
                for text, a, b, kind in r["chains"]:
                    if text not in by_text:
                        by_text[text] = parts.Chains(text, mirrored=True)
                    CH = by_text[text]
                    for s in (a, b):
                        item = CH.items[CH.resolve(s)]
                        (touch if kind == "touching" else floats).append(item)
                        walks.append(item[2])
                pr = parts.tree_problem(kM, touch, floats)
                if pr is None:
                    res, chosen, tool, steps = "dead", None, "first test", 0
                else:
                    hm, use, on = pr
                    res, chosen, tool, steps = parts.decide(hm, on, cap, sat)
                tot[f"T {r['T']} {res}"] += 1
                line = dict(route=r["route"], rows=r["rows"], value=r["value"], T=r["T"], chains=r["chains"],
                            result=res, tool=tool, steps=steps, finish="any")
                if res == "works":
                    loops = sorted(int(use[o]) for o in chosen)
                    w = parts.build(r["route"], walks, loops)
                    line.update(loops=loops, length=len(w) if w else None, string=w)
                    print("WORKS", r["route"], r["T"], line["length"], flush=True)
                fh.write(json.dumps(line) + "\n")
    return dict(tot)


if __name__ == "__main__":
    t0 = time.time()
    a = sys.argv
    if a[1] == "one":
        tot = one(a[2], a[3], a[4], float(a[5]), float(a[6]), a[7:])
    elif a[1] in ("pairs", "harvest"):
        own = [x[7:].split(",") for x in a[8:] if x.startswith("chains=")]
        tot = pairs(a[2], float(a[3]), int(a[4]), [int(x) for x in a[5].split(",")], int(a[6]), int(a[7]),
                    [x for x in a[8:] if not x.startswith("chains=")], harvest=a[1] == "harvest",
                    **(dict(chain_texts=tuple(own[0])) if own else {}))
    else:
        tot = any_finish(a[2], float(a[3]), float(a[4]), a[5:])
    print("done", dict(sorted(tot.items())), f"{time.time() - t0:.1f} s", flush=True)
