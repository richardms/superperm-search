"""Glue every word of a list with every word of another, in parts, each glued main path kept once (issue 305).

    python glue_parts.py A.txt B.txt MINVALUE MAXVALUE LEAST SIZE OUTDIR

`glue.glue` (issue 273) on the words SIZE*P .. SIZE*(P+1)-1 of A (part P, both readings) with every word of B (both
readings), the five joins of three letters as glue, values from MINVALUE to MAXVALUE, at least LEAST rows from each
word.  A main path is kept once for each profile: its value, its 1-cycles in order (`extend.ident`, the same for the
mirror image) and the pure loops a finish of it may use (`lay_other.loops_digest`, read in the direction that gives
the ident).  One order of 1-cycles can come at two values (Codex, issue 273; `glue_keys.py`), and two spellings of one
main path can allow other pure loops (a join of three letters passes through other permutations than a step inside a
row; Codex, issues 292 and 305), so a verdict for one spelling does not hold for the other.  OUTDIR/part_P.jsonl gets
one line for each profile not met in an earlier part (the glue fields of the first spelling met, with `a` the line
number in A), then a summary line: words, glued, different routes, main paths (value and 1-cycles in order) and
profiles met first in this part, seconds.  A part already written is skipped, and a part is
written whole or not at all, so the run can stop and go on.
"""
from __future__ import annotations

import glob
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / 'experiments' / 'between_ends'))
import glue as G  # noqa: E402
import lay_other as LO  # noqa: E402
from superperm.routes import lay, mirror  # noqa: E402


def part_files(outdir):
    return sorted(glob.glob(os.path.join(outdir, 'part_*.jsonl')), key=lambda p: int(p.rsplit('_', 1)[1].split('.')[0]))


def profile(route):
    """(value, 1-cycles in order, digest of the pure loops a finish may use) of a main path, the same for its mirror
    image."""
    k, m = lay(route, 7), lay(mirror(route), 7)
    a, b = tuple(k.cycles), tuple(m.cycles)
    return k.score, min(a, b), LO.loops_digest(route if a <= b else mirror(route))


def known_profiles(outdir):
    """The profiles of every main path in the parts written so far."""
    known = set()
    for p in part_files(outdir):
        for x in open(p):
            r = json.loads(x)
            if 'route' in r:
                known.add(profile(r['route']))
    return known


def glue_part(A, B, P, size, minv, maxv, least, known):
    """The rows and the summary of part P; adds the new profiles to `known`."""
    t0 = time.time()
    chunk = A[P * size:(P + 1) * size]
    routes, glued = {}, 0
    for r in G.glue(chunk, B, 'all3', minv, least, maxv):
        glued += 1
        if r['route'] not in routes:
            r['a'] += P * size
            routes[r['route']] = r
    orders = {k[:2] for k in known}
    rows, new_orders = [], 0
    for route, r in routes.items():
        k = profile(route)
        if k not in known:
            known.add(k)
            rows.append(r)
            if k[:2] not in orders:
                orders.add(k[:2])
                new_orders += 1
    return rows, dict(summary=True, part=P, words=len(chunk), glued=glued, routes=len(routes), new_orders=new_orders,
                      new_paths=len(rows), seconds=round(time.time() - t0, 1))


def run(A, B, minv, maxv, least, size, outdir):
    os.makedirs(outdir, exist_ok=True)
    known = known_profiles(outdir)
    for P in range((len(A) + size - 1) // size):
        out = os.path.join(outdir, f'part_{P}.jsonl')
        if os.path.exists(out):
            continue
        rows, summ = glue_part(A, B, P, size, minv, maxv, least, known)
        tmp = out + '.tmp'
        with open(tmp, 'w') as fh:
            for r in rows:
                fh.write(json.dumps(r) + '\n')
            fh.write(json.dumps(summ) + '\n')
        os.replace(tmp, out)
        print(P, summ['glued'], summ['routes'], summ['new_orders'], summ['new_paths'], summ['seconds'],
              flush=True)


def main():
    fa, fb, minv, maxv, least, size, outdir = sys.argv[1:8]
    A = [x.split()[0] for x in open(fa) if x.strip()]
    B = [x.split()[0] for x in open(fb) if x.strip()]
    run(A, B, int(minv), int(maxv), int(least), int(size), outdir)


if __name__ == '__main__':
    main()
