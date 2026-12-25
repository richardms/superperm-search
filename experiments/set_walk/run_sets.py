"""Every main path on file that has a known finish: is there a better walk through the same set of 1-cycles?

    python experiments/set_walk/run_sets.py OUT.jsonl [PROCS] [SMALL]

Reads every data file with main paths that come with strings or loops, groups the main paths by the set of
1-cycles they visit, and for each set writes one line:

- `least_rows`: the fewest rows of any partition of the set.
- If the best walk on file has that many rows and no join beyond three letters: verdict "least possible".
- Sets of at most SMALL (150) 1-cycles: every main path of lower cost is searched from every start
  (five-letter joins included; longer joins cost more than the room there is, see `room`).
- Larger sets: `fewest_links` over all partitions into the fewest rows.  The verdict says whether a better walk
  is excluded among the partitions that refine a fewest-row partition.

Finished sets are skipped when the program is started again.
"""
from __future__ import annotations

import collections
import glob
import gzip
import json
import lzma
import os
import sys
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

from rewalk import N, cost_of, fewest_links, lay, least_rows, parse, search, walk_on_rows  # noqa: E402


def _open(f):
    return gzip.open(f, "rt") if f.endswith(".gz") else lzma.open(f, "rt") if f.endswith(".xz") else open(f)


def sets_on_file(data=ROOT / "data"):
    """{set of 1-cycles: [(value, cost, rows, route, sources)]} of every main path with a finish on file."""
    routes = collections.defaultdict(set)
    for f in sorted(glob.glob(str(data / "*" / "*.jsonl*"))):
        if "set_walk" in f or ("route_training_set" in f and "routes.jsonl" not in f):
            continue
        with _open(f) as fh:
            for line in fh:
                r = json.loads(line)
                if not isinstance(r.get("route"), str):
                    break
                has = bool(r.get("loops") and "length" in r) or "string" in r or bool(r.get("strings"))
                if "label" in r:                      # the training set: only its working main paths of seven symbols
                    has = r["label"] == "works" and r.get("n") == 7 and r.get("kind") == "kernel"
                if has:
                    routes[r["route"]].add(os.path.basename(os.path.dirname(f)))
    sets = {}
    for text, src in routes.items():
        try:
            parse(text)
        except ValueError:
            continue
        k = lay(text, N, 0)
        if k is not None and k.score >= 5:
            sets.setdefault(frozenset(k.cycles), []).append((int(k.score), cost_of(text), len(k.rows), text, sorted(src)))
    return sets


def one(args):
    cycles, walks, small = args
    S = sorted(cycles)
    walks = sorted(walks, key=lambda w: (w[1], w[3]))
    value, known, rows, route, _ = walks[0]
    line = {"size": len(S), "route": route, "value": value, "cost": known, "rows": rows, "walks_on_file": len(walks),
            "sources": sorted({s for w in walks for s in w[4]})}
    base, proved = least_rows(S, 120, 1)
    line.update(least_rows=base, least_rows_proved=proved, room=known - 1 - base)
    if proved and base == known:
        line.update(method="rows", verdict="least possible")
    elif len(S) <= small:
        res = search(S, known - 1, five=True, cap=4 * 10**9, procs=1)
        line.update(method="search", search=res,
                    verdict="BETTER WALK" if res["found"] else "open" if res["out_of_steps"] else "least possible")
    else:
        res = fewest_links(S, base, seconds=900, threads=1)
        line.update(method="fewest rows", fewest=res)
        if res["status"] == "optimal":
            line["cost_with_fewest_rows"] = base + res["links"]          # rings of rows allowed: a lower bound
            line["verdict"] = "no better walk on a fewest-row partition" if base + res["links"] >= known else "open"
            if base + res["links"] < known:                              # the bound leaves room: forbid the rings
                answer, walk, facts = walk_on_rows(S, base, seconds=1800, threads=1)
                line.update(exact=facts, walk=walk)
                if "links" in facts:
                    line["cost_with_fewest_rows"] = base + facts["links"]
                    if base + facts["links"] >= known:
                        line["verdict"] = "no better walk on a fewest-row partition"
                    elif answer == "walk" and facts["cost"] < known:
                        line["verdict"] = "BETTER WALK"
        else:
            line["verdict"] = "open"
    return line


if __name__ == "__main__":
    out = sys.argv[1]
    procs = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    small = int(sys.argv[3]) if len(sys.argv) > 3 else 150
    done = set()
    if os.path.exists(out):
        done = {json.loads(x)["route"] for x in open(out)}
    sets = sets_on_file()
    jobs = []
    for cycles, walks in sorted(sets.items(), key=lambda kv: (len(kv[0]), min(w[3] for w in kv[1]))):
        best = sorted(walks, key=lambda w: (w[1], w[3]))[0][3]
        if best not in done:
            jobs.append((cycles, walks, small))
    print(f"{len(sets)} sets on file, {len(jobs)} to do", flush=True)
    with Pool(procs) as pool, open(out, "a") as fh:
        for line in pool.imap_unordered(one, jobs):
            fh.write(json.dumps(line) + "\n")
            fh.flush()
            print(line["size"], line["value"], line["cost"], line["least_rows"], line["method"], line["verdict"],
                  line["route"][:50], flush=True)
