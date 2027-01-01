"""How close is a new finish to the published ones?  Shared loops under the best renaming and direction.

Two strings can differ everywhere on the page and still be near relatives: the same loops, one of them threaded
into the main path differently.  This measure does not depend on how the symbols are named or on the direction
of reading: for a new finish X and a published finish Y it is the largest number of loops (whole 2-cycles)
that g(X) and Y share, over the 5,040 renamings g and the two directions.

usage: relatives.py [STRINGS.jsonl]      default data/mirror_finish/strings_mirror.jsonl
       5,906 strings are compared with the 83 of data/known/egan_7_5906_all83.txt, 5,907 strings with the
       strings of data/corpus/first_corpus/strings_5907.txt (all on the main path 66666[4321]66666[4321]66666[4321]66666).
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from superperm.corpus import decode  # noqa: E402
from superperm.kernel import tables  # noqa: E402
from superperm.routes import _perm  # noqa: E402

N = 7


def loop_maps() -> np.ndarray:
    """(10,080 x 840): row k is the map on 2-cycles of the k-th symmetry (5,040 renamings, each also reversed)"""
    t = tables(N)
    perms, place, index = _perm(N)
    tc = np.asarray(t.tc_cycles)
    # Two 1-cycles that are neighbours in a 2-cycle lie in a second 2-cycle as well (x hops over y = y hops over
    # x), so a 2-cycle is named here by two of its 1-cycles that no other 2-cycle shares.
    owners: dict[tuple[int, int], list[int]] = {}
    for q, row in enumerate(tc):
        for a, b in itertools.combinations(sorted(row.tolist()), 2):
            owners.setdefault((a, b), []).append(q)
    pair = np.full((t.n_cycles, t.n_cycles), -1, np.int32)
    first = np.zeros((len(tc), 2), np.int64)
    for q, row in enumerate(tc):
        mine = [ab for ab in itertools.combinations(sorted(row.tolist()), 2) if owners[ab] == [q]]
        first[q] = mine[0]
        for a, b in mine:
            pair[a, b] = pair[b, a] = q
    out = np.zeros((2 * 5040, len(tc)), np.int32)
    k = 0
    for g in itertools.permutations(range(N)):
        g = np.array(g)
        for view in (perms, perms[:, ::-1]):
            ph = index[g[view] @ place]
            sr = np.zeros(t.n_cycles, np.int64)
            sr[t.cyc] = t.cyc[ph]
            out[k] = pair[sr[first[:, 0]], sr[first[:, 1]]]
            k += 1
    assert (out >= 0).all() and (np.sort(out, axis=1) == np.arange(len(tc))).all()
    return out


def published(length: int) -> list[tuple[str, list[int]]]:
    """(main path, loops) of the published strings of that length"""
    if length == 5906:
        strings = [line.split()[0] for line in open(ROOT / "data/known/egan_7_5906_all83.txt") if line.strip()]
    else:
        strings = [line.split()[0] for line in open(ROOT / f"data/corpus/first_corpus/strings_{length}.txt") if line.strip()]
    out = []
    for s in strings:
        if len(s) != length:
            continue
        r = decode(s, N)
        if r is not None:
            out.append((r[0].replace("-", "[4321]"), sorted(r[1])))
    return out


def nearest(loops, maps: np.ndarray, B: np.ndarray) -> tuple[int, int]:
    """-> (most loops shared with a row of B under any symmetry, index of that row)"""
    x = np.zeros(maps.shape[1], np.float32)
    x[list(loops)] = 1
    A = np.zeros(maps.shape, np.float32)
    np.put_along_axis(A, maps, np.broadcast_to(x, maps.shape), axis=1)   # indicator of g(X)
    shared = A @ B.T
    k = int(shared.argmax())
    return int(round(float(shared.flat[k]))), k % B.shape[0]


if __name__ == "__main__":
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data/mirror_finish/strings_mirror.jsonl"
    rows = [json.loads(line) for line in open(src)]
    maps = loop_maps()
    for length in sorted({r["length"] for r in rows}):
        pub = published(length)
        if not pub:
            continue
        B = np.zeros((len(pub), maps.shape[1]), np.float32)
        for i, (_, loops) in enumerate(pub):
            B[i, loops] = 1
        seen = {}
        for r in rows:
            if r["length"] != length or "loops" not in r:
                continue
            best, i = nearest(r["loops"], maps, B)
            key = (r["route"], best, len(r["loops"]), pub[i][0])
            seen[key] = seen.get(key, 0) + 1
        print(f"{length:,}: compared with {len(pub)} published finishes")
        for (route, best, total, other), count in sorted(seen.items()):
            print(f"  {route}: {count} string(s) share {best} of {total} loops with the nearest, on {other}")
