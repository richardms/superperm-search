"""Exact verdicts for every fill that fill.py wrote.

usage: judge.py FILLS.jsonl OUT.json [SECONDS 20]

Old family: loops only (superperm.forest.settle). Second family: loops, two whole 3-cycles and one loop with a hole
(finish.py), which gives 5,905 from value 23. Its fills are also tried with three whole 3-cycles and no hole (5,904).
A known main path is checked like any other."""
import json
import multiprocessing as mp
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
SECONDS = float(sys.argv[3]) if len(sys.argv) > 3 else 20.0


def one(a):
    family, text = a
    if family == "old":
        from superperm.forest import settle
        return text, dict(verdict=settle(text, 7, cap=300_000)[0])
    from finish import finish
    r, better = finish(text, 2, 1, SECONDS), finish(text, 3, 0, SECONDS)
    return text, dict(verdict=r["result"], why=r.get("why"), seconds=r["seconds"], length=len(r.get("string", "")),
                      three=better["result"], string=better.get("string"))


if __name__ == "__main__":
    recs = [json.loads(x) for x in open(sys.argv[1])]
    todo = sorted({(r["family"], t) for r in recs for m in r["methods"].values() for t in m["fills"]})
    with mp.Pool(4) as pool:
        res = dict(pool.imap_unordered(one, todo, chunksize=2))
    json.dump(res, open(sys.argv[2], "w"), indent=0)
