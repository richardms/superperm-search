"""The classes of strings of one length that the repository's data writes out (issue 216).

    python experiments/region_walk/stored_strings.py LENGTH OUT.txt [--n 7] [--skip PATH ...]

Reads every file under data/ (gzip and xz unpacked; the string elements of `.npz` arrays read individually, other members as UTF-32 and as Latin-1 text),
takes every word of exactly LENGTH digits 1 to N, and writes the canonical forms (`region_novel.canon`) of those that
are superpermutations of N symbols, one class a line, sorted by sha256 as `family_relink.family` numbers them.  The
list is what `lagrange_sweep.py --known` excludes in a harvest of other strings of that length.  Strings that the data
holds only by name or by main path are not in it; check new strings by name as well (as `tests/test_family_relink.py`
does).
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import lzma
import re
import sys
import zipfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import region_novel as N  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def texts(path: Path):
    """The text of a data file, or of each member of an archive."""
    raw = path.read_bytes()
    if path.suffix == ".gz":
        raw = gzip.decompress(raw)
    elif path.suffix == ".xz":
        raw = lzma.decompress(raw)
    if path.suffix == ".npz":
        with zipfile.ZipFile(path) as z:
            for m in z.namelist():
                b = z.read(m)
                if m.endswith(".npy"):
                    try:
                        a = np.load(io.BytesIO(b), allow_pickle=False)
                    except (ValueError, OSError):
                        a = None
                    if isinstance(a, np.ndarray) and a.dtype.kind in ("U", "S"):
                        for x in a.flat:
                            yield str(x) if a.dtype.kind == "U" else bytes(x).decode("latin-1")
                        continue
                yield b.decode("latin-1")
                yield b[: len(b) - len(b) % 4].decode("utf-32-le", errors="ignore")
        return
    yield raw.decode("latin-1")


def stored(length: int, n: int = 7, root: Path = ROOT, skip=()) -> list:
    pat = re.compile("(?<![0-9])[1-%d]{%d}(?![0-9])" % (n, length))
    skip = {Path(p).resolve() for p in skip}
    words = set()
    for p in sorted((root / "data").rglob("*")):
        if p.is_file() and p.resolve() not in skip:
            for t in texts(p):
                words.update(pat.findall(t))
    keys = {N.canon(w) for w in words if len(set(w)) == n and N.is_superpermutation(w, n)}
    return sorted(keys, key=lambda k: hashlib.sha256(k.encode()).hexdigest())


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("length", type=int)
    ap.add_argument("out")
    ap.add_argument("--n", type=int, default=7)
    ap.add_argument("--skip", nargs="*", default=())
    a = ap.parse_args(argv)
    keys = stored(a.length, a.n, skip=a.skip)
    Path(a.out).write_text("".join(k + "\n" for k in keys))
    print(len(keys), "classes")


if __name__ == "__main__":
    main()
