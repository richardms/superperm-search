"""Give every string of data/corpus/index.jsonl its structure family.

Two strings belong together when a chain of strings links them in which each shares at least 75% of its walked
2-cycles with the next, under the best renaming and direction (the measure of ../structure_census/structure.py,
at the level that note calls the telling one).  Strings of all lengths are grouped together, with the published
strings of data/known as further links.  A family is named after the published or first-corpus strings in it, and
otherwise "f" and the fingerprint of its string found first.

usage: families.py [SCRATCH_DIR]     needs g++; a few minutes on 4 cores
"""
from __future__ import annotations

import collections
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "structure_census"))
from gather import ROOT, canonical, lines, read_index, write_index  # noqa: E402
from structure import maps, walked  # noqa: E402

PART = 0.75
NAMED = (("record", "data/corpus/first_corpus/strings_5905.txt"), ("egan_5906", "data/known/egan_7_5906_all83.txt"),
         ("four_3cycles_5907", "data/corpus/first_corpus/strings_5907.txt"), ("jupiter_5907", "data/known/5907-jupiter.txt"),
         ("egan_5908", "data/known/5908-egan.txt"), ("derived_5912", "data/known/5912-derived-from-872.txt"))


def shared_all(X: np.ndarray, scratch: Path) -> np.ndarray:
    exe, sets = scratch / "pairs", X.astype(np.uint8).tobytes()
    key, out = scratch / "sets", scratch / "out"
    shape = (len(X), len(X))
    expected = len(X) ** 2 * np.dtype(np.int32).itemsize
    if out.exists() and out.stat().st_size == expected and key.exists() and key.read_bytes() == sets:
        return np.fromfile(out, np.int32).reshape(shape)
    subprocess.run(["g++", "-O3", "-march=native", "-pthread", "-o", str(exe), str(HERE / "pairs.cpp")], check=True)
    np.asarray(maps(), np.int32).tofile(scratch / "maps")
    out.unlink(missing_ok=True)  # never associate a previous matrix with a new key
    key.write_bytes(sets)
    with tempfile.TemporaryDirectory(dir=scratch) as folder:
        result = Path(folder) / "out"
        subprocess.run([str(exe), str(scratch / "maps"), str(key), str(result), str(os.cpu_count())], check=True)
        if result.stat().st_size != expected:
            raise ValueError("wrong size for the pairwise overlap matrix")
        matrix = np.fromfile(result, np.int32).reshape(shape)
        result.replace(out)
        return matrix


def groups(S: np.ndarray, size: np.ndarray, part: float = PART) -> np.ndarray:
    label = np.full(len(S), -1)
    for i in range(len(S)):
        if label[i] < 0:
            stack, label[i] = [i], i
            while stack:
                a = stack.pop()
                near = np.flatnonzero((S[a] >= part * np.maximum(size[a], size)) & (label < 0))
                label[near] = i
                stack.extend(near.tolist())
    return label


def main(scratch: Path) -> None:
    entries = read_index()
    words = {e["string"] for e in entries}
    extra = dict.fromkeys(canonical(w) for f in sorted((ROOT / "data/known").rglob("*.txt")) for w in lines(f))
    everything = [e["string"] for e in entries] + [w for w in extra if w not in words]
    X = np.array([walked(w) for w in everything])
    S = shared_all(X, scratch)
    label = groups(S, X.sum(axis=1))
    at = {w: i for i, w in enumerate(everything)}
    names = {}
    for name, f in NAMED:
        for w in lines(ROOT / f)[:1]:
            names.setdefault(label[at[canonical(w)]], name)
    oldest = {}                                             # so that a name outlives later, shorter strings
    for e in sorted(entries, key=lambda e: e["found"]):
        oldest.setdefault(label[at[e["string"]]], e)
    for e in entries:
        k = label[at[e["string"]]]
        e["family"] = names.get(k) or "f" + oldest[k]["sha"][:8]
    write_index(entries)
    count = collections.defaultdict(collections.Counter)
    for e in entries:
        count[e["family"]][(e["technique"], e["length"])] += 1
    print(len(count), "families")
    for f, c in sorted(count.items(), key=lambda x: -sum(x[1].values()))[:25]:
        print(f, sum(c.values()), c.most_common(6))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        main(Path(sys.argv[1]))
    else:
        with tempfile.TemporaryDirectory() as d:
            main(Path(d))
