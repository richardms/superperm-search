"""The main paths of the second 5,905 family, read off its strings (issue 344's list, LAUNAY_FAMILY.txt.xz).

usage: family.py STRINGS.txt.xz OUT.json

An excursion leaves a permutation by a step that is not its rotation and comes back at the rotation (a loop, a whole
3-cycle, the loop with a hole). What is in no excursion is the main path. Strings whose closed parts are joined where
they share a 1-cycle read the same way. Every path is laid out again and its value and 1-cycles are checked."""
import collections
import json
import lzma
import multiprocessing as mp
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm import routes as R  # noqa: E402
from superperm.kernel import tables  # noqa: E402

T = tables(7)
PERMS, PLACE, INDEX = R._perm(7)
LO = int(PERMS.min())
W1, W2, CYC = np.asarray(T.w1).tolist(), np.asarray(T.w2).tolist(), np.asarray(T.cyc).tolist()
POW = PLACE.tolist()


def readings(s):
    """the one or two main paths of a string"""
    a = np.frombuffer(s.encode(), np.uint8).astype(np.int64) - 49 + LO
    win = np.lib.stride_tricks.sliding_window_view(a, 7)
    ok = (np.sort(win, 1) == np.arange(LO, LO + 7)).all(1)
    every = INDEX[win[ok] @ PLACE].tolist()
    assert len(set(every)) == 5040
    first, last = list(dict.fromkeys(every)), list(dict.fromkeys(every[::-1]))[::-1]   # a join can pass a permutation
    found = {t for t in map(follow, [first] if first == last else [first, last]) if t}  # that is visited elsewhere
    return sorted(found, key=lambda t: (-(R.lay(t, 7) or R.lay("6", 7)).score, t))


def main_path(s):
    """One reading: the highest value, then the first in the alphabet. data/route_net_second/main_paths.json was made
    before ties were broken that way, so for some paths it holds the other reading of the same strings."""
    return next(iter(readings(s)), None)


def follow(seq):
    pos = {p: i for i, p in enumerate(seq)}
    text, d, i = "", 1, 0
    while i < len(seq) - 1:
        p, q = seq[i], seq[i + 1]
        if q == W1[p]:
            i += 1
        elif pos[W1[p]] > i + 1:                      # an excursion: go on where it comes back
            i = pos[W1[p]]
        elif q == W2[p]:
            d, i = d + 1, i + 1
        else:
            x, y = PERMS[p].tolist(), PERMS[q].tolist()
            k = next(k for k in range(1, 8) if x[k:] == y[:7 - k])
            if k < 3:
                return None
            code = "".join(str(x.index(c) + 1) for c in y[7 - k:])
            text, d, i = text + str(d) + ("" if code == "321" else f"[{code}]"), 1, i + 1
    return text + str(d)


if __name__ == "__main__":
    with lzma.open(sys.argv[1], "rt") as f:
        strings = [x.strip() for x in f if x[0] != "#"]
    with mp.Pool(4) as pool:
        texts = pool.map(main_path, strings, chunksize=200)
    count = collections.Counter(min(t, R.mirror(t)) for t in texts if t)
    rows = []
    for t, c in sorted(count.items()):
        k = R.lay(t, 7)
        rows.append(dict(route=t, strings=c, value=k and k.score, cycles=k and len(k.cycles), rows=len(R.parse(t))))
    print(len(strings), "strings,", sum(t is None for t in texts), "not read,", len(rows), "main paths", collections.Counter((r["value"], r["cycles"], r["rows"]) for r in rows))
    json.dump(rows, open(sys.argv[2], "w"), indent=0)
