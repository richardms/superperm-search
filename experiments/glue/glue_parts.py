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
written whole or not at all, so the run can stop and go on. A run.json manifest binds the ordered word lists and
search parameters. Resume only intact contiguous parts of that run; preserve old or incompatible output and use
a fresh directory. One writer per output directory.
"""
from __future__ import annotations

import glob
import hashlib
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
    return k.score, min(a, b), LO.loops_digest(route, k) if a <= b else LO.loops_digest(mirror(route), m)


def digest(value):
    return hashlib.sha256(json.dumps(value, separators=(',', ':'), sort_keys=True).encode()).hexdigest()


def bind_manifest(path, config, existing):
    """Publish the configuration before any part; never adopt unbound old results."""
    path = Path(path)
    if path.exists():
        if json.loads(path.read_text()) != config:
            raise ValueError(f"{path}: different run configuration; use a fresh output")
    else:
        if existing:
            raise ValueError(f"{path}: existing output has no manifest; preserve it and use a fresh output")
        tmp = path.with_suffix(path.suffix + '.tmp')
        tmp.write_text(json.dumps(config) + '\n')
        os.replace(tmp, path)


def read_records(path):
    """An interrupted last line (even valid JSON without newline) is not a receipt."""
    # Keep CRLF visible so a truncated final CR cannot pass as a complete line.
    with open(path, newline="") as fh:
        for i, line in enumerate(fh, 1):
            try:
                r = json.loads(line)
                if not line.endswith('\n') or not isinstance(r, dict):
                    raise ValueError("incomplete record")
            except ValueError as exc:
                raise ValueError(f"{path}: invalid receipt at line {i}; preserve output") from exc
            yield r


def validated_parts(outdir):
    """Return the run configuration, unique profiles and source rows of an intact part prefix."""
    config = json.loads((Path(outdir) / 'run.json').read_text())
    n, size = config['na'], config['size']
    known, orders, rows = set(), set(), []
    for P, p in enumerate(part_files(outdir)):
        def bad():
            raise ValueError(f"{p}: inconsistent part receipt; preserve output and use a fresh directory")
        if Path(p).name != f'part_{P}.jsonl' or P * size >= n:
            bad()
        records = list(read_records(p))
        if not records:
            bad()
        batch, summ = records[:-1], records[-1]
        if (summ.get('summary') is not True or summ.get('part') != P
                or summ.get('words') != min(size, n - P * size)
                or summ.get('new_paths') != len(batch)
                or not all(type(summ.get(k)) is int for k in ('glued', 'routes', 'new_orders', 'new_paths'))
                or not 0 <= summ['new_orders'] <= len(batch) <= summ['routes'] <= summ['glued']):
            bad()
        old_orders = len(orders)
        for r in batch:
            if ('summary' in r or not isinstance(r.get('route'), str)
                    or type(r.get('a')) is not int or not P * size <= r['a'] < min(n, (P + 1) * size)
                    or type(r.get('b')) is not int or not 0 <= r['b'] < config['nb']
                    or type(r.get('value')) is not int or not config['minv'] <= r['value'] <= config['maxv']):
                bad()
            k = profile(r['route'])
            if k in known or k[0] != r['value']:
                bad()
            known.add(k)
            orders.add(k[:2])
        if len(orders) - old_orders != summ['new_orders']:
            bad()
        rows.extend(batch)
    return config, known, rows


def known_profiles(outdir):
    """The profiles of every verified part written so far."""
    return validated_parts(outdir)[1]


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
    if size <= 0 or least <= 0 or minv > maxv:
        raise ValueError("invalid glue parameters")
    os.makedirs(outdir, exist_ok=True)
    config = dict(version=1, A=digest(A), B=digest(B), na=len(A), nb=len(B),
                  minv=minv, maxv=maxv, least=least, size=size, codes='all3')
    bind_manifest(Path(outdir) / 'run.json', config, bool(part_files(outdir)))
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
