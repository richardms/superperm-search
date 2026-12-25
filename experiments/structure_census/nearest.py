"""How new is a string?  The stored string with the nearest structure, and how far it is.

usage: nearest.py STRING_FILE [STRING_FILE...]
       each file: strings of seven symbols, one per line (other words on a line are ignored)
Compares with the strings of data/structure_census/walked.npz (census.py).  "apart 0" means: the same loops and
rows of 5 and 6 as a stored string, up to renaming, direction and re-reading.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from structure import shared, walked  # noqa: E402

STORE = HERE.parents[1] / "data" / "structure_census" / "walked.npz"


def nearest(strings, store=STORE) -> list[dict]:
    d = np.load(store)
    Y = np.unpackbits(d["walked"], axis=1)[:, :840].astype(bool)
    X = np.array([walked(w) for w in strings])
    S = shared(X, Y)
    apart = np.maximum(X.sum(axis=1)[:, None], Y.sum(axis=1)[None, :]) - S
    out = []
    for i, w in enumerate(strings):
        j = int(apart[i].argmin())
        out.append(dict(length=len(w), walked=int(X[i].sum()), apart=int(apart[i, j]), nearest=str(d["sha"][j]),
                        nearest_length=int(d["length"][j]), nearest_source=str(d["source"][j])))
    return out


if __name__ == "__main__":
    ws = []
    for f in sys.argv[1:]:
        ws += [x.split()[0] for x in open(f) if x.strip() and x.split()[0].isdigit() and len(x.split()[0]) > 5000]
    for r in nearest(ws):
        print(f"{r['length']:,} letters, {r['walked']} walked 2-cycles: {r['apart']} apart from a stored string of "
              f"{r['nearest_length']:,} ({r['nearest_source']}, {r['nearest']})")
