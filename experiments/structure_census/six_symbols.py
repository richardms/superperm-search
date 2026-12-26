"""The same census on six symbols: the 45,116 known strings of 872 letters, for comparison (issue 77).

Walked 2-cycles on six symbols: at least 3 of the 5 two-letter steps (a loop takes 5, a row of 5 takes 4, a row
of 4 takes 3).  Strings are compared under the 720 renamings and both directions of reading.

usage: six_symbols.py [STRINGS.txt.xz] [OUT_DIR]      about 7 minutes on one core

Writes OUT_DIR/six_symbols.npz (per string: structure number; per structure: its walked 2-cycles, the number of
strings, how far the nearest other structure is) and OUT_DIR/six_symbols.json (the numbers of the write-up).
"""
from __future__ import annotations

import collections
import itertools
import json
import lzma
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from structure import classes, steps2  # noqa: E402
from superperm.kernel import tables  # noqa: E402
from superperm.routes import _perm  # noqa: E402

N = 6
STRINGS = Path("/mnt/project-files/superperm/data/known/n6_minimal_872_all45116.txt.xz")


def loop_maps(n: int = N) -> np.ndarray:
    """(2 n! x number of 2-cycles): where every renaming, read forwards and backwards, sends each 2-cycle."""
    t = tables(n)
    perms, place, index = _perm(n)
    tc = np.asarray(t.tc_cycles)
    owners = {}
    for q, row in enumerate(tc):
        for ab in itertools.combinations(sorted(row.tolist()), 2):
            owners.setdefault(ab, []).append(q)
    pair = np.full((t.n_cycles, t.n_cycles), -1, np.int32)
    first = np.zeros((len(tc), 2), np.int64)
    for q, row in enumerate(tc):
        mine = [ab for ab in itertools.combinations(sorted(row.tolist()), 2) if owners[ab] == [q]]
        first[q] = mine[0]
        for a, b in mine:
            pair[a, b] = pair[b, a] = q
    out = []
    for g in itertools.permutations(range(n)):
        g = np.array(g)
        for view in (perms, perms[:, ::-1]):
            ph = index[g[view] @ place]
            sr = np.zeros(t.n_cycles, np.int64)
            sr[t.cyc] = t.cyc[ph]
            out.append(pair[sr[first[:, 0]], sr[first[:, 1]]])
    out = np.array(out, np.int32)
    assert (out >= 0).all() and (np.sort(out, axis=1) == np.arange(len(tc))).all()
    return out


def read_strings(path=STRINGS) -> list[str]:
    return [x.split()[0] for x in lzma.open(path, "rt") if x.strip() and x[0].isdigit()]


def structures(X: np.ndarray, M: np.ndarray) -> np.ndarray:
    """Structure number of every row of X (boolean, strings x 2-cycles): rows get the same number exactly when
    one is the image of the other under one of the maps."""
    inv = np.argsort(M, axis=1)
    ids: dict[bytes, int] = {}
    label = np.zeros(len(X), np.int32)
    for i, x in enumerate(X):
        label[i] = ids.setdefault(min(map(bytes, np.packbits(x[inv], axis=1))), len(ids))
    return label


def shared(X: np.ndarray, M: np.ndarray, Y: np.ndarray | None = None) -> np.ndarray:
    """The most walked 2-cycles row i of X and row j of Y (default X) can be made to have in common."""
    inv = np.argsort(M, axis=1)
    B = np.ascontiguousarray((X if Y is None else Y).T.astype(np.float32))
    S = np.zeros((len(X), B.shape[1]), np.int16)
    for i, x in enumerate(X):
        S[i] = (x[inv].astype(np.float32) @ B).max(axis=0)
    return S


def census(path=STRINGS, out_dir=ROOT / "data" / "structure_census") -> dict:
    ws = read_strings(path)
    M = loop_maps(N)
    C = np.array([steps2(w, N) for w in ws], np.int8)
    X = C >= N - 3
    label = structures(X, M)
    k = int(label.max()) + 1
    reps = np.array([np.flatnonzero(label == c)[0] for c in range(k)])
    R = X[reps]
    S = shared(R, M).astype(np.int32)
    size = R.sum(1)
    big = np.maximum(size[:, None], size[None, :])
    D = big - S
    iu = np.triu_indices(k, 1)
    near = (D + 99 * np.eye(k, dtype=np.int32)).min(1)

    def renamed(w):
        m: dict[str, str] = {}
        return "".join(m.setdefault(c, str(len(m) + 1)) for c in w)

    groups = {}
    for name, kw in (("at most 1 apart", dict(apart=1)), ("at most 2 apart", dict(apart=2)),
                     ("share 90%", dict(part=0.9)), ("share 75%", dict(part=0.75)), ("share half", dict(part=0.5))):
        sizes = sorted(collections.Counter(np.asarray(classes(S, size, **kw)).tolist()).values(), reverse=True)
        groups[name] = dict(classes=len(sizes), largest=sizes[:5])
    summary = dict(
        strings=len(ws), letters=sorted(set(map(len, ws))),
        different_up_to_renaming_and_direction=len({min(renamed(w), renamed(w[::-1])) for w in ws}),
        own_mirror_image=sum(renamed(w) == renamed(w[::-1]) for w in ws),
        step_profiles=[[list(p), c] for p, c in collections.Counter(
            tuple(np.bincount(c, minlength=N)[1:].tolist()) for c in C).most_common(6)],
        walked_sizes=sorted(collections.Counter(X.sum(1).tolist()).items()),
        structures=k, strings_per_structure=sorted(collections.Counter(np.bincount(label).tolist()).items()),
        nearest_other_structure=sorted(collections.Counter(near.tolist()).items()),
        pairs_apart=sorted(collections.Counter(D[iu].tolist()).items()),
        pairs_apart_median=float(np.median(D[iu])), pairs_apart_largest=int(D[iu].max()),
        pairs_apart_median_part=round(float(np.median((D / big)[iu])), 3), groups=groups)
    out_dir = Path(out_dir)
    np.savez_compressed(out_dir / "six_symbols.npz", structure=label, walked=np.packbits(R, axis=1),
                        strings=np.bincount(label), nearest=near.astype(np.int16))
    with open(out_dir / "six_symbols.json", "w") as f:
        json.dump(summary, f, indent=1)
    return summary


if __name__ == "__main__":
    s = census(*(sys.argv[1:3]))
    print(json.dumps({k: v for k, v in s.items() if k != "pairs_apart"}, indent=1))
