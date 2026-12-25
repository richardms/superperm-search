"""The known main paths of 5,905: which symbol can be barred from hopping, and how many of the published
strings come out of finishes with that symbol barred.

usage: known_5905.py OUT.jsonl [SEEDS default 40] [FOLDER with all published 5,905 strings]

Reads the working main paths of value 15 from data/route_training_set/routes.jsonl.gz.  One line per main path:
the verdict for each of the seven symbols (cap 2 million steps), and the number of different strings found over
the seeds with the symbol that works.  The last line is the summary.
"""
from __future__ import annotations

import glob
import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from hops import read  # noqa: E402
from superperm.corpus import canonical  # noqa: E402
from superperm.routes import parse  # noqa: E402
from whole import whole  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def known_paths() -> list[str]:
    out = []
    for line in gzip.open(ROOT / "data" / "route_training_set" / "routes.jsonl.gz", "rt"):
        r = json.loads(line)
        if r["n"] == 7 and r["label"] == "works" and r["score"] == 15:
            out.append(r["route"])
    return out


if __name__ == "__main__":
    out = sys.argv[1]
    seeds = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    folder = sys.argv[3] if len(sys.argv) > 3 else str(ROOT / "data" / "known" / "5905")
    published = {canonical(s) for f in glob.glob(folder.rstrip("/") + "/*") for s in read(f, 7)}
    found, lines = set(), []
    for text in known_paths():
        verdict = {}
        for z in range(7):
            r = whole(text, [z], 2e6)
            verdict[z + 1] = [r["result"], r["nodes"]]
        works = [z for z, v in verdict.items() if v[0] == "works"]
        mine = set()
        for z in works:
            for seed in range(seeds):
                r = whole(text, [z - 1], 2e6, seed)
                if r["result"] == "works" and r["length"] == 5905:
                    mine.add(canonical(r["string"]))
        found |= mine
        lines.append(dict(route=text, rows=len(parse(text)),
                          never_hop=works, verdict=verdict, strings=len(mine), published=len(mine & published)))
        print(len(lines), works, len(mine), flush=True)
    summary = dict(summary=True, main_paths=len(lines), seeds=seeds,
                   paths_with_exactly_one_symbol=sum(1 for r in lines if len(r["never_hop"]) == 1),
                   other_cases_dead=sum(1 for r in lines for v in r["verdict"].values() if v[0] == "dead"),
                   other_cases_open=sum(1 for r in lines for v in r["verdict"].values() if v[0] == "open"),
                   strings_found=len(found), of_them_published=len(found & published), published=len(published))
    with open(out, "w") as f:
        for r in lines:
            f.write(json.dumps(r) + "\n")
        f.write(json.dumps(summary) + "\n")
    print(summary)
