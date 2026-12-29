"""Tables for `longpaths.cpp`: the make (joins and rows), its value bounds and the renamings.

    python experiments/long_paths/tables.py JOINS ROWS MMAX OUT

JOINS as in experiments/powers/powers.py (`321,4321`, `all3`, ...), ROWS e.g. 643.  Writes OUT (binary tables),
OUT.names (the joins, one a line), OUT.json (joins, rows and the bound `gain`) and OUT.inv (for every permutation x
and 1-cycle c the 1-cycle that the renaming of permutation 0 to x takes to c: 5040 x 720 int16).

`gain[m]` is the largest value of a main path of this make with at most m rows, worked out exactly by
experiments/every_path/allpaths.py.
"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in (ROOT, ROOT / "experiments" / "every_path", ROOT / "experiments" / "long_palindromes",
          ROOT / "experiments" / "powers"):
    sys.path.insert(0, str(p))

import allpaths  # noqa: E402
import powers  # noqa: E402
from superperm.routes import join_table  # noqa: E402


def write(joins, rows, mmax, out):
    names, ji, jt, cost, cyc, w1i, w2, through = allpaths.tables(joins)
    gain = allpaths.gains(joins, rows, mmax)
    members = [[] for _ in range(int(through.max()) + 1)]
    for c in range(through.shape[0]):
        for q in through[c]:
            members[int(q)].append(c)
    members = np.array(members, np.int32)
    with open(out, "wb") as fh:
        fh.write(struct.pack("7i", len(cyc), through.shape[0], members.shape[0], len(names), len(ji), len(rows), mmax))
        for a in (cyc, w1i, w2, through, members, jt, cost, ji, np.array(sorted(rows, reverse=True), np.int32),
                  np.array(gain, np.int32)):
            fh.write(np.ascontiguousarray(a, np.int32).tobytes())
    Path(out + ".names").write_text("\n".join(names) + "\n")
    Path(out + ".json").write_text(json.dumps({"joins": joins, "names": names, "rows": rows, "gain": gain}))
    # the renamings; they must carry every step of the walk with them
    act, comp = powers.renamings()
    every = np.arange(len(cyc))
    for j in names:
        t = join_table(7, j)
        assert (comp[every, t[0]] == t).all(), j
    assert (comp[every, w1i[0]] == w1i).all() and (comp[every, w2[0]] == w2).all()
    assert (act[every, cyc[0]] == cyc).all()
    inv = np.zeros_like(act)
    inv[every[:, None], act] = np.arange(act.shape[1])[None, :]
    inv.astype(np.int16).tofile(out + ".inv")
    return names, gain


if __name__ == "__main__":
    names, gain = write(powers.join_codes(sys.argv[1]), [int(c) for c in sys.argv[2]], int(sys.argv[3]), sys.argv[4])
    print(names, gain)
