"""The smallest defect on the known main paths of 5,905 that are mirror-symmetric as sets of 1-cycles.

usage: known.py OUT.jsonl [SECONDS 120]
One line per main path: the verdict of near.py with DEFECT 8, 9 and 10 (10 gives a string of 5,905).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from near import ROOT, mirror_map, near_finish  # noqa: E402

SOURCE = ROOT / "data" / "cross_finish" / "every_finish_5905.jsonl"


def known(seconds: float = 120.0, source=SOURCE) -> list[dict]:
    out = []
    for line in open(source):
        r = json.loads(line)
        if mirror_map(r["route"]) is None:
            continue
        rec = dict(route=r["route"], loops=len(r["finishes"][0]))
        for defect in (8, 9, 10):
            t = near_finish(r["route"], defect, seconds)
            rec[f"defect_{defect}"] = {k: t[k] for k in ("result", "conflicts", "cuts", "seconds", "unpaired", "length")
                                       if k in t}
        out.append(rec)
    return out


if __name__ == "__main__":
    rows = known(float(sys.argv[2]) if len(sys.argv) > 2 else 120.0)
    with open(sys.argv[1], "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(len(rows), "main paths;", {d: sorted({r[f"defect_{d}"]["result"] for r in rows}) for d in (8, 9, 10)},
          "| longest", max(r[f"defect_{d}"]["seconds"] for r in rows for d in (8, 9, 10)), "s")
