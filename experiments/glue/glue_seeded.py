"""Glue in parts as glue_parts.py does, leaving out the profiles of an earlier run (issue 305, part 2).

    python glue_seeded.py A.txt B.txt SEED.txt MINVALUE MAXVALUE LEAST SIZE OUTDIR

The same parts and the same lines as `glue_parts.py` (part P: the words SIZE*P .. SIZE*(P+1)-1 of A, both readings,
glued with every word of B, both readings, the five joins of three letters, values MINVALUE to MAXVALUE, at least LEAST
rows from each word; one line for each profile not met in an earlier part, then the part's summary line), except that
a main path whose profile (`glue_parts.profile`: value, 1-cycles in order, allowed pure loops) is the profile of a main
path of SEED.txt (one route a line, the first word of the line) is not kept either.  Used for a second generation:
the working main paths of one run glued again with the words, without the main paths that run already kept.  The
summary counts (glued, routes) are of every gluing, before any main path is left out; new_orders counts the orders of
1-cycles met neither in SEED.txt nor in an earlier part.  A part already written is skipped and a part is written whole
or not at all, so the run can stop and go on.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import glue_parts as GP  # noqa: E402


def read_routes(path):
    return [x.split()[0] for x in open(path) if x.strip()]


def seed_profiles(routes):
    return {GP.profile(r) for r in routes}


def kept_profiles(outdir):
    """The profiles of the main paths in the parts written so far."""
    known = set()
    for p in GP.part_files(outdir):
        for x in open(p):
            r = json.loads(x)
            if 'route' in r:
                known.add(GP.profile(r['route']))
    return known


def run(A, B, seed, minv, maxv, least, size, outdir):
    os.makedirs(outdir, exist_ok=True)
    known = seed_profiles(seed) | kept_profiles(outdir)
    for P in range((len(A) + size - 1) // size):
        out = os.path.join(outdir, f'part_{P}.jsonl')
        if os.path.exists(out):
            continue
        rows, summ = GP.glue_part(A, B, P, size, minv, maxv, least, known)
        tmp = out + '.tmp'
        with open(tmp, 'w') as fh:
            for r in rows:
                fh.write(json.dumps(r) + '\n')
            fh.write(json.dumps(summ) + '\n')
        os.replace(tmp, out)
        print(P, summ['glued'], summ['routes'], summ['new_orders'], summ['new_paths'], summ['seconds'], flush=True)


def main():
    fa, fb, fs, minv, maxv, least, size, outdir = sys.argv[1:9]
    run(read_routes(fa), read_routes(fb), read_routes(fs), int(minv), int(maxv), int(least), int(size), outdir)


if __name__ == '__main__':
    main()
