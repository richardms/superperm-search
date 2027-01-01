"""Exact verdicts for every fill that fill.py wrote.

usage: judge.py FILLS.jsonl OUT.json [SECONDS 20]

Old family: loops only (superperm.forest.settle). Second family: loops, two whole 3-cycles and one loop with a hole
(finish.py), which gives 5,905 from value 23. Its fills are also tried with three whole 3-cycles and no hole (5,904).
A known main path is checked like any other. OUT.json is written again every few seconds; a
second call skips what is settled there and tries "open" ones again."""
import json
import multiprocessing as mp
import os
import sys
import time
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


def save(res, path):
    Path(path + ".part").write_text(json.dumps(res, indent=0))
    os.replace(path + ".part", path)


def settled(v):
    return "open" not in (v["verdict"], v.get("three"))


if __name__ == "__main__":
    recs = [json.loads(x) for x in open(sys.argv[1])]
    todo = sorted({(r["family"], t) for r in recs for m in r["methods"].values() for t in m["fills"]})
    res = json.loads(Path(sys.argv[2]).read_text()) if Path(sys.argv[2]).exists() else {}
    todo = [x for x in todo if x[1] not in res or not settled(res[x[1]])]
    last = time.time()
    try:
        with mp.Pool(4) as pool:
            for text, v in pool.imap_unordered(one, todo, chunksize=2):
                res[text] = v
                if time.time() - last > 5:
                    save(res, sys.argv[2])
                    last = time.time()
    finally:
        save(res, sys.argv[2])
