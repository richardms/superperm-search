"""Walk main paths toward longer ones (issue 50).

Start from working main paths.  The first generation extends each at either end by up to L rows of total
value DELTA0; later generations extend the BEAM longest new ones by rows of total value 0.  Extensions that
the exact loop solver finishes are kept.  The walk ends when a generation finds none.

usage: walk.py GOAL|START.jsonl OUT.jsonl L DELTA0 JOINS CAP PROCS GENS BEAM [SEED]
"""
from __future__ import annotations

import json
import random
import sys
import time
from multiprocessing import Pool

from extend import N, extensions, ident, read_routes, work
from superperm.routes import lay, mirror, parse
from chains import join_codes


def gen(a):
    text, L, delta, spec = a
    codes = join_codes(spec)
    out = []
    for t in (text, mirror(text)):
        out += extensions(t, L, delta, codes)
    return text, out


if __name__ == "__main__":
    src, outp, L, delta0, spec, cap, procs, gens, beam = sys.argv[1:10]
    L, delta0, cap, procs, gens, beam = int(L), int(delta0), int(float(cap)), int(procs), int(gens), int(beam)
    rng = random.Random(int(sys.argv[10]) if len(sys.argv) > 10 else 1)
    frontier = read_routes(src)
    seen = {ident(t) for t in frontier}
    t0 = time.time()
    with Pool(procs) as p, open(outp, "a") as f:
        for g in range(gens):
            delta = delta0 if g == 0 else 0
            cand = {}
            for text, exts in p.imap_unordered(gen, [(t, L, delta, spec) for t in frontier], chunksize=2):
                for e in exts:
                    k = ident(e)
                    if k not in seen and k not in cand:
                        cand[k] = (e, text)
            res = {"works": 0, "dead": 0, "open": 0}
            new = []
            src_of = {v[0]: (k, v[1]) for k, v in cand.items()}
            for text, r, nodes in p.imap_unordered(work, [(v[0], cap) for v in cand.values()], chunksize=20):
                res[r] += 1
                if r == "works":
                    k, parent = src_of[text]
                    seen.add(k)
                    la = lay(text, N)
                    rec = {"gen": g, "route": text, "rows": len(parse(text)), "cycles": len(la.cycles), "score": la.score,
                           "nodes": nodes, "parent": parent}
                    new.append(rec)
                    f.write(json.dumps(rec) + "\n")
            f.flush()
            rows = sorted(r["rows"] for r in new)
            print(f"generation {g}: from {len(frontier)}, extensions {len(cand)}, {res}, rows of the new ones "
                  f"{rows[:1]} to {rows[-1:]}, {time.time() - t0:.0f}s", flush=True)
            if not new:
                break
            rng.shuffle(new)
            new.sort(key=lambda r: -r["rows"])
            frontier = [r["route"] for r in new[:beam]]
