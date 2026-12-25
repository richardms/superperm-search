"""Every main path of one value, without any symmetry asked for, as input for `chain_verdicts.py one`.

    python experiments/chain_parts/paths_of_value.py VALUE MMAX OUT.jsonl

Rows 6/4/3, joins 321 and [4321], at most MMAX rows, value exactly VALUE (any value, not only multiples of 5: a
chain beside the path changes the total).  One of each mirror pair, from `experiments/every_path/allpaths.py`.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for p in (HERE.parents[1], HERE.parent / "every_path"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import allpaths                                               # noqa: E402
from superperm.routes import mirror                           # noqa: E402


def paths(value: int, mmax: int) -> list[str]:
    found, counts, nodes = allpaths.grow(mmax, value, ["321", "4321"], [6, 4, 3], any_value=True, keep_all=True)
    return sorted({min(t, mirror(t)) for t, v, m, good in found if v == value})


if __name__ == "__main__":
    value, mmax, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    texts = paths(value, mmax)
    with open(out, "w") as fh:
        for text in texts:
            rows = len(text.replace("[4321]", ""))
            fh.write(json.dumps(dict(route=text, rows=rows, value=value)) + "\n")
    print(len(texts), "main paths of value", value, "with at most", mmax, "rows")
