"""How new are the strings of some files?  usage: how_new.py FILE [FILE...]

Each line of a file is "length string" or a bare string of seven symbols.  Prints, for each length, how many
different strings there are (up to renaming and reversal), how many of them are in none of the stored sets (the
corpus index, the census of issue 77 and the 98 published classes of 5,905), and for the new ones how many walked
2-cycles apart they are from the nearest string of the census (0: the same loops, rows of 5 and rows of 6 as a
stored string, up to renaming, direction and re-reading; see experiments/structure_census/nearest.py)."""
from __future__ import annotations

import collections
import gzip
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "structure_census"))
from superperm.corpus import canonical  # noqa: E402
from superperm.routes import build_string  # noqa: E402


def sha(s: str) -> str:
    return hashlib.sha256(canonical(s).encode()).hexdigest()[:16]


def stored(corpus: bool = True) -> set[str]:
    """Names (sha) of the stored strings: the census of issue 77, the 98 published classes of 5,905 and, unless
    corpus is False, the corpus index (which grows when strings are added to the corpus)."""
    known = {json.loads(x)["sha"] for x in gzip.open(ROOT / "data" / "structure_census" / "strings.jsonl.gz", "rt")}
    if corpus:
        known |= {json.loads(x)["sha"] for x in open(ROOT / "data" / "corpus" / "index.jsonl")}
    for x in map(json.loads, open(ROOT / "data" / "cross_finish" / "every_finish_5905.jsonl")):
        for f in x["finishes"]:
            known.add(sha(build_string(x["route"], sorted(f), 7, 0)))
    return known


def read(paths) -> list[str]:
    out = []
    for p in paths:
        opener = gzip.open if str(p).endswith(".gz") else open
        for line in opener(p, "rt"):
            if line.strip():
                out.append(line.split()[-1])
    return out


def how_new(strings, known=None):
    """-> (count of different strings by length, list of the new ones, first seen first)."""
    known = stored() if known is None else known
    seen, by, new = set(), collections.Counter(), []
    for s in strings:
        h = sha(s)
        if h in seen:
            continue
        seen.add(h)
        by[len(s)] += 1
        if h not in known:
            new.append(s)
    return by, new


if __name__ == "__main__":
    from nearest import nearest
    by, new = how_new(read(sys.argv[1:]))
    nb = collections.Counter(len(s) for s in new)
    res = nearest(new) if new else []
    for L in sorted(by):
        ap = collections.Counter(r["apart"] for r in res if r["length"] == L)
        print(f"{L}: {by[L]} different, {nb.get(L, 0)} new; walked 2-cycles apart from the census:",
              dict(sorted(ap.items())))
