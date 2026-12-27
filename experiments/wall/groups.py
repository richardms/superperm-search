"""Group sizes: a test that proves some main paths dead before any search (issue 155).

Join two off-path 1-cycles when some option of the finish problem (the options of `fast_settle`: every usable
loop, hung from its 1-cycle on the main path, or from any of its six if it has none) brings both in.  Every option
brings in five 1-cycles of one group, so in a finish each group is split into sets of five: a main path with a group
whose size is not a multiple of five has no finish with whole loops.  The commonest case is a lone loop: a usable
loop with all six 1-cycles off the path that no other usable loop reaches.  Its six 1-cycles are a group of 6, and
the loop can bring in only five of them.

    python experiments/wall/groups.py IN.jsonl DEAD.jsonl OPEN.jsonl

DEAD gets the main paths that fail, with `groups` (the sizes, largest first) and `lone` (the number of lone loops);
OPEN gets the other lines of IN unchanged.
"""
import json
import sys
from pathlib import Path

import numpy as np
from numba import njit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tree_size import fs, options  # noqa: E402


@njit(cache=True)
def _roots(brings, on):
    """The group of every off-path 1-cycle (-1 on the path): union-find over the options."""
    NR = on.shape[0]
    uf = np.arange(NR)
    for o in range(brings.shape[0]):
        ra = brings[o, 0]
        while uf[ra] != ra:
            uf[ra] = uf[uf[ra]]
            ra = uf[ra]
        for b in range(1, brings.shape[1]):
            rc = brings[o, b]
            while uf[rc] != rc:
                uf[rc] = uf[uf[rc]]
                rc = uf[rc]
            if rc != ra:
                uf[rc] = ra
    out = np.full(NR, -1, np.int64)
    for c in range(NR):
        if not on[c]:
            x = c
            while uf[x] != x:
                x = uf[x]
            out[c] = x
    return out


def groups(text):
    """-> (sizes of the groups of off-path 1-cycles, largest first; number of lone loops), or None when the
    options leave no finish possible at all (the count of off-path 1-cycles, or no usable option)."""
    s = options(text)
    if s is None:
        return None
    hang, brings, ro, rn, on = s
    roots = _roots(brings, on)
    members = {}
    for c in np.flatnonzero(~on):
        members.setdefault(int(roots[c]), []).append(int(c))
    loops = {frozenset(int(c) for c in row) for row in fs.TC}
    lone = sum(1 for m in members.values() if len(m) == 6 and frozenset(m) in loops)
    return sorted((len(m) for m in members.values()), reverse=True), lone


def fails(text) -> bool:
    """True if the test proves the main path dead (also when no finish can fit at all)."""
    g = groups(text)
    return g is None or any(size % fs.NB for size in g[0])


if __name__ == "__main__":
    nd = no = 0
    with open(sys.argv[2], "w") as dead, open(sys.argv[3], "w") as rest:
        for line in open(sys.argv[1]):
            r = json.loads(line)
            g = groups(r["route"])
            if g is None or any(size % fs.NB for size in g[0]):
                r["groups"], r["lone"] = (None, None) if g is None else g
                dead.write(json.dumps(r) + "\n")
                nd += 1
            else:
                rest.write(line)
                no += 1
    print(nd, "dead by group sizes,", no, "left", flush=True)
