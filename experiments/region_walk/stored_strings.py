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


DIGITS = re.compile("[0-9]*")


class Runs:
    """The words of `shortest` to `longest` digits 1 to n that stand alone (no digit beside them): `findall(t)` gives
    what `re.findall("(?<![0-9])[1-n]{shortest,longest}(?![0-9])", t)` gives, in the same order.  It looks only at
    every `shortest`-th character, since a run that long cannot lie between two of them, so reading all of data/ takes
    a fraction of a second where the pattern takes many."""

    def __init__(self, shortest: int, longest: int | None = None, n: int = 7):
        if shortest < 1 or not 1 <= n <= 9:
            raise ValueError(f"shortest {shortest}, n {n}")
        self.shortest, self.longest = shortest, shortest if longest is None else longest
        self.letters = b"123456789"[:n]

    @staticmethod
    def whole(t: str) -> bool:
        return not t.encode("utf-8", "surrogatepass").translate(None, b"0123456789")

    def around(self, t: str, i: int, done: int) -> tuple:
        """Where the digits around place i begin (`done` or later) and end.  Most long words have a line to
        themselves or stand in quotes: try those two first."""
        for stop in "\n\"":
            a, b = t.rfind(stop, done, i) + 1, t.find(stop, i, i + self.longest + 1)
            if b >= 0 and a >= done and i - a < self.shortest and self.whole(t[a:b]):
                return a, b
        before = t[max(done, i - self.shortest + 1):i]  # `shortest` back is no digit, or is read already
        return i - len(before) + len(before.rstrip("0123456789")), DIGITS.match(t, i).end()

    def findall(self, t: str) -> list:
        out, step, i, done = [], self.shortest, self.shortest - 1, 0
        while i < len(t):
            if t[i] in "0123456789":
                a, b = self.around(t, i, done)
                if step <= b - a <= self.longest and not t[a:b].encode().translate(None, self.letters):
                    out.append(t[a:b])
                done, i = b, b
            i += step
        return out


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


def names_in(raw: bytes, names) -> set:
    """Which of these short names (hex digits, one length) stand somewhere in some bytes, as plain text or as UTF-32:
    `{n for n in names if n.encode() in raw or n.encode("utf-32-le") in raw}`, in one pass."""
    names = set(names)
    if not names:
        return set()
    size = len(next(iter(names)))
    assert all(len(n) == size and not n.strip("0123456789abcdef") for n in names)
    out = {n for n in names if (n.isdigit() or n.isalpha()) and n.encode() in raw}
    # every other name has a letter next to a digit, which is rare in this data: look for these pairs
    wanted = np.zeros(1 << 16, dtype=bool)
    for n in names:
        for a, b in zip(n, n[1:]):
            if a.isdigit() != b.isdigit():
                wanted[int.from_bytes((a + b).encode(), sys.byteorder)] = True
                break
    found = [wanted[np.frombuffer(raw, dtype=np.uint16, offset=o, count=(len(raw) - o) // 2)] for o in (0, 1)
             if len(raw) > o + 1]
    places = sum(int(np.count_nonzero(f)) for f in found)
    if not places:
        parts = []
    elif places * 200 < len(raw):  # read only what lies around them
        at = np.sort(np.concatenate([2 * np.flatnonzero(f) + o for o, f in enumerate(found)]))
        starts = at[np.diff(at, prepend=-4 * size) >= 2 * size]
        ends = at[np.diff(at, append=at[-1] + 4 * size) >= 2 * size]
        parts = [raw[max(0, a - size):b + size + 1] for a, b in zip(starts.tolist(), ends.tolist())]
    else:
        parts = [raw]
    longer = []
    for m in re.findall(b"[0-9a-f]{%d,}" % size, b"\n".join(parts)):
        if len(m) == size:
            if (n := m.decode()) in names:
                out.add(n)
        elif not m.isdigit():  # a run of digits holds no name with a letter in it
            longer.append(m)
    longer = b" ".join(longer)
    out |= {n for n in names - out if n.encode() in longer}
    if b"\0\0\0" in raw:
        packed = raw.replace(b"\0", b"")
        out |= {n for n in names - out if n.encode() in packed and n.encode("utf-32-le") in raw}
    return out


def named(names, folder: Path | None = None, root: Path = ROOT, skip=()) -> set:
    """Which of these short names a file of data/ holds (gzip, xz and npz unpacked), but for the files in `skip` and,
    with a note's own `folder`, for its files and the lines of data/corpus gathered from it."""
    seen = set()
    for p in sorted((root / "data").rglob("*")):
        if p.is_file() and p not in skip and folder not in p.parents:
            for raw in unpacked(p, contents(p, folder)):
                seen |= names_in(raw, names)
    return seen


def unpacked(path: Path, raw: bytes) -> list:
    """The bytes of a data file unpacked, or of each member of an archive."""
    if path.suffix == ".gz":
        return [gzip.decompress(raw)]
    if path.suffix == ".xz":
        return [lzma.decompress(raw)]
    if path.suffix == ".npz":
        with zipfile.ZipFile(path) as z:
            return [z.read(m) for m in z.namelist()]
    return [raw]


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


def packed(length: int, n: int = 7, root: Path = ROOT, skip=()):
    """The strings of this length in each packed collection of the corpus that has some, a set a collection (`skip`:
    resolved paths).  They were checked and made canonical when they were packed."""
    listed = root / "data" / "corpus" / "collections.json"
    for c in json.loads(listed.read_text())["collections"] if listed.exists() else ():
        p = listed.parent / c["strings"]
        if c["n"] == n and str(length) in c["by_length"] and p.resolve() not in skip:
            with lzma.open(p, "rt") as fh:
                yield {w for w in map(str.strip, fh) if len(w) == length}


def stored(length: int, n: int = 7, root: Path = ROOT, skip=()) -> list:
    pat = Runs(length, n=n)
    skip = {Path(p).resolve() for p in skip}
    words = set()
    for p in sorted((root / "data").rglob("*")):
        if p.is_file() and p.resolve() not in skip:
            for t in texts(p):
                words.update(pat.findall(t))
    keys = {N.canon(w) for w in words if len(set(w)) == n and N.is_superpermutation(w, n)}
    for words in packed(length, n, root, skip):
        keys.update(words)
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
