"""Every symmetry of the set of 1-cycles of a main path.

A finish depends only on which 1-cycles the main path visits.  The 5,040 renamings of the symbols, each with
and without reversal, give 10,080 maps on the 720 1-cycles; this lists the ones that keep the set of a main
path.  A main path that is its own mirror image has two (the identity and the mirror).  More than two means a
set with rotational symmetry as well, such as a closed chain cut open.

usage: symmetries.py LIST.jsonl[.gz] OUT.jsonl
OUT: one line per main path: order (number of maps), renamings (those without reversal), and the maps
themselves as [renaming, reversed 0|1] when there are at most 12.
"""
from __future__ import annotations

import gzip
import itertools
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm.kernel import tables  # noqa: E402
from superperm.routes import _perm, lay  # noqa: E402

N = 7
T = tables(N)
perms, place, index = _perm(N)
LO = int(perms.min())
CYC = np.asarray(T.cyc)


def maps():
    """-> (table of 10,080 maps on the 1-cycles, their names (renaming, reversed))"""
    rows, names = [], []
    for rho in itertools.permutations(range(N)):
        p = np.zeros(N + LO, np.int64)
        p[np.arange(N) + LO] = np.array(rho) + LO
        for rev in (0, 1):
            image = index[p[perms[:, ::-1] if rev else perms] @ place]
            sr = np.zeros(T.n_cycles, np.int64)
            sr[CYC] = CYC[image]
            rows.append(sr)
            names.append(("".join(str(x + 1) for x in rho), rev))
    return np.array(rows, np.int16), names


def symmetries(text: str, table, names):
    """the maps that keep the set of 1-cycles of the main path"""
    m = np.zeros(T.n_cycles, bool)
    m[lay(text, N, 0).cycles] = True
    return [names[k] for k in np.flatnonzero((m[table] == m).all(axis=1))]


if __name__ == "__main__":
    table, names = maps()
    src, out = sys.argv[1], sys.argv[2]
    t0, tally = time.time(), {}
    with (gzip.open(src, "rt") if src.endswith(".gz") else open(src)) as f, open(out, "w") as g:
        for x in f:
            r = json.loads(x)
            keep = symmetries(r["route"], table, names)
            pure = sum(1 for _, rev in keep if not rev)
            g.write(json.dumps(dict(route=r["route"], order=len(keep), renamings=pure,
                                    maps=keep if len(keep) <= 12 else None)) + "\n")
            tally[len(keep)] = tally.get(len(keep), 0) + 1
    print("main paths by number of symmetries:", sorted(tally.items()), round(time.time() - t0), "s")
