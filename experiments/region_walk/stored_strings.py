"""The classes of strings of one length that the repository's data writes out (issue 216).

    python experiments/region_walk/stored_strings.py LENGTH OUT.txt [--n 7] [--skip PATH ...]

Reads every file under data/ (gzip and xz unpacked; in `.npz` files each element of a string array, and each row of
a one-byte integer array, as a line of its own, other members as Latin-1 and UTF-32 text), takes every word of
exactly LENGTH digits 1 to N, and writes the
canonical forms (`region_novel.canon`) of those that are superpermutations of N symbols, one class a line, sorted by
sha256 as `family_relink.family` numbers them.  The packed part of data/corpus (`.lzma` files, see
`gather_corpus/bulk.py`) is read through its list, `collections.json`; `texts` and `contents` do not unpack it.  The list is what `lagrange_sweep.py --known` excludes in a harvest of
other strings of that length.  Strings that the data holds only by name or by main path are not in it; check new
strings by name as well (as `tests/test_family_relink.py` does).
"""
from __future__ import annotations

import argparse
import functools
import gzip
import hashlib
import io
import json
import lzma
import re
import sys
import zipfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import region_novel as N  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


@functools.lru_cache(maxsize=None)
def gathered_from(folder: Path, root: Path = ROOT) -> frozenset:
    """The lines of data/corpus, as (file, line number from 1), that hold a string gathered from a file of this
    folder: the string itself in its `gathered/` file, and its entry in `index.jsonl`."""
    corpus, inside = root / "data" / "corpus", folder.relative_to(root).as_posix() + "/"
    out = set()
    with open(corpus / "index.jsonl") as fh:
        for i, line in enumerate(fh, 1):
            e = json.loads(line)
            # a source on a branch is written `branch:path`
            if e.get("source", "").rsplit(":", 1)[-1].startswith(inside):
                out |= {(corpus / "index.jsonl", i), (corpus / e["file"], e["line"])}
    return frozenset(out)


# files that only name strings stored before them: the list of an audit, and the seeds of a control
AUDIT_LISTS = frozenset({"pantone_upper_replay/prior_audit_hashes.txt.xz", "price_gap_paired/summary.json"})


def contents(path: Path, but: Path | None = None) -> bytes:
    """The bytes of a data file; with `but`, a folder of data/, without the lines of data/corpus gathered from it.
    An experiment whose strings were new keeps that check after they are gathered: every other line still counts.
    The lists in AUDIT_LISTS then count as empty: they name strings stored before, whoever found them."""
    if but and "/".join(path.parts[-2:]) in AUDIT_LISTS:
        return lzma.compress(b"") if path.suffix == ".xz" else b""
    raw = path.read_bytes()
    drop = {i for p, i in gathered_from(but) if p == path} if but else ()
    if drop:
        raw = b"".join(x for i, x in enumerate(raw.splitlines(keepends=True), 1) if i not in drop)
    return raw


def texts(path: Path, but: Path | None = None):
    """The text of a data file, or of each member of an archive (`but` as in `contents`)."""
    raw = contents(path, but)
    if path.suffix == ".gz":
        raw = gzip.decompress(raw)
    elif path.suffix == ".xz":
        raw = lzma.decompress(raw)
    if path.suffix == ".npz":
        with zipfile.ZipFile(path) as z:
            for m in z.namelist():
                b = z.read(m)
                a = None
                if m.endswith(".npy"):
                    try:
                        a = np.load(io.BytesIO(b), allow_pickle=False)
                    except (ValueError, OSError):  # objects (no pickles here) or not an array after all
                        a = None
                if isinstance(a, np.ndarray) and readable(a):
                    yield array_text(a)
                    continue
                # any other member, raw text included (Codex's fallback, PR #219)
                yield b.decode("latin-1")
                yield b[: len(b) - len(b) % 4].decode("utf-32-le", errors="ignore")
        return
    yield raw.decode("latin-1")


def readable(a: np.ndarray) -> bool:
    """Arrays read element by element: strings, and one-byte integers (a row a word)."""
    return a.dtype.kind in "US" or (a.dtype.kind in "iu" and a.dtype.itemsize == 1)


def array_text(a: np.ndarray) -> str:
    """The words an array holds, one element (string arrays) or one row (one-byte integer arrays, as Latin-1) a line,
    so that neighbouring elements of the same length do not run together."""
    if a.dtype.kind in "US":
        return "\n".join(x.decode("latin-1") if isinstance(x, bytes) else x for x in a.ravel().tolist())
    if a.dtype.kind in "iu" and a.dtype.itemsize == 1 and a.size:
        rows = a.reshape(-1, a.shape[-1]) if a.ndim > 1 else a.reshape(1, -1)
        return "\n".join(r.astype(np.uint8).tobytes().decode("latin-1") for r in rows)
    return ""


def stored(length: int, n: int = 7, root: Path = ROOT, skip=()) -> list:
    pat = re.compile("(?<![0-9])[1-%d]{%d}(?![0-9])" % (n, length))
    skip = {Path(p).resolve() for p in skip}
    words = set()
    for p in sorted((root / "data").rglob("*")):
        if p.is_file() and p.resolve() not in skip:
            for t in texts(p):
                words.update(pat.findall(t))
    keys = {N.canon(w) for w in words if len(set(w)) == n and N.is_superpermutation(w, n)}
    listed = root / "data" / "corpus" / "collections.json"
    for c in json.loads(listed.read_text())["collections"] if listed.exists() else ():
        p = listed.parent / c["strings"]
        if c["n"] == n and str(length) in c["by_length"] and p.resolve() not in skip:
            with lzma.open(p, "rt") as fh:                          # checked and canonical when they were packed
                keys.update(w for w in map(str.strip, fh) if len(w) == length)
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
