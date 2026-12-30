"""Settle every main path of the parts of glue_parts.py once (issue 305).

    python settle_parts.py OUTDIR CAP PROCS OUT.jsonl

Each main path of OUTDIR/part_*.jsonl goes to the exact loop solver `settle` with CAP nodes; OUT gets one line each
(the glue fields, result, nodes, and the loops of a finish when it works).  Main paths already in OUT are skipped, so
the run can stop and go on.  A sidecar OUT.jsonl.run.json binds the glue manifest and node cap. Refuse invalid,
unbound or incompatible result receipts instead of appending; preserve the old output. One writer per output.
The ones left open go to the SAT finisher (`experiments/sat_finish/sat_list.py`).
"""
from __future__ import annotations

import json
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / 'experiments' / 'between_ends'))
import extend as E  # noqa: E402
from glue_parts import bind_manifest, digest, read_records, validated_parts  # noqa: E402


def one(a):
    r, cap = a
    res, loops, nodes = E.settle(r['route'], 7, 0, cap)
    r = dict(r, result=res, nodes=int(nodes))
    if res == 'works':
        r['loops'] = [int(q) for q in loops]
    return r


def todo(outdir, out):
    _, _, source = validated_parts(outdir)
    paths = {r['route']: r for r in source}
    done = set()
    if os.path.exists(out):
        for r in read_records(out):
            route = r.get('route')
            if (not isinstance(route, str) or route not in paths or route in done
                    or any(r.get(k) != v for k, v in paths[route].items())
                    or r.get('result') not in ('works', 'dead', 'open')
                    or type(r.get('nodes')) is not int or r['nodes'] < 0
                    or (r['result'] == 'works' and not isinstance(r.get('loops'), list))
                    or (r['result'] != 'works' and 'loops' in r)):
                raise ValueError(f"{out}: inconsistent settled receipt; preserve output")
            done.add(route)
    return [r for r in source if r['route'] not in done]


def run(outdir, cap, procs, out):
    config, _, _ = validated_parts(outdir)
    bind_manifest(str(out) + '.run.json', dict(version=1, glue=digest(config), cap=cap),
                  os.path.exists(out))
    rows = todo(outdir, out)
    t0 = time.time()
    with Pool(procs) as pool, open(out, 'a') as fh:
        for r in pool.imap_unordered(one, [(r, cap) for r in rows], chunksize=4):
            fh.write(json.dumps(r) + '\n')
            fh.flush()
    return dict(settled=len(rows), seconds=round(time.time() - t0))


def main():
    outdir, cap, procs, out = sys.argv[1], int(float(sys.argv[2])), int(sys.argv[3]), sys.argv[4]
    print(json.dumps(run(outdir, cap, procs, out)), flush=True)


if __name__ == '__main__':
    main()
