"""Are the working fills new? Builds every finish of each and looks the strings up in the family's list.

usage: known.py VERDICTS.json FAMILY.json STRINGS.txt.xz [OUT.txt for strings that are not listed]

One string can have two main paths: a join such as 132 passes a permutation that the string also visits elsewhere."""
import json
import lzma
import multiprocessing as mp
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from finish import finish  # noqa: E402
from superperm.routes import mirror  # noqa: E402


def canonical(s):
    return min("".join(str(w[:7].index(c) + 1) for c in w) for w in (s, s[::-1]))


def strings(text):
    r = finish(text, 2, 1, 60, every=True)
    return text, r["result"], [canonical(a["string"]) for a in r["answers"]]


if __name__ == "__main__":
    with lzma.open(sys.argv[3], "rt") as f:
        listed = {canonical(x.strip()) for x in f if x.strip() and x[0] != "#"}
    paths = {x["route"] for x in json.load(open(sys.argv[2]))}
    works = [t for t, v in json.load(open(sys.argv[1])).items() if v["verdict"] == "works"]
    other = sorted({min(t, mirror(t)) for t in works} - paths)
    with mp.Pool(4) as pool:
        got = pool.map(strings, other, chunksize=2)
    new = {s for _, _, ss in got for s in ss} - listed
    print(len(works), "working fills,", len(other), "other main paths, results", {r for _, r, _ in got},
          "finishes of each", sorted({len(ss) for _, _, ss in got}), "strings not in the list", len(new))
    if len(sys.argv) > 4:
        Path(sys.argv[4]).write_text("".join(s + "\n" for s in sorted(new)))
