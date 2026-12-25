"""Which main paths are a union of rule sets?  Exact list for short main paths (rows of 3 to 6, three-letter joins).

usage: rule_census.py LMAX VMIN OUT.jsonl
Writes every main path of at most LMAX rows and value >= VMIN (count of 1-cycles a multiple of 5) that fits a
rule, with the number of fitting (still symbol, side) pairs and whether the rule gives a checked string.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import json
import sys
import time

import numpy as np

from superperm.kernel import tables
from superperm.routes import join_table
from rulefit import N, fits, rule_strings

T = tables(N)
CYC, W1I, W2 = T.cyc.tolist(), T.w1_inv.tolist(), T.w2.tolist()
JO = ["321", "312", "231", "132", "213"]
JT = {j: join_table(N, j).tolist() for j in JO}


def census(lmax, vmin, out):
    seen = bytearray(T.n_cycles)
    cyc_list = []
    stats = {"paths": 0, "fit": 0, "nodes": 0}
    f = open(out, "w")

    def rec(e, text, rows, value):
        for d in (6, 5, 4, 3):
            if value + d - 5 + (lmax - rows - 1) < vmin:
                continue
            x, placed, ok, ee = None, 0, True, e
            for q in range(d):
                c = CYC[ee]
                if seen[c]:
                    ok = False
                    break
                seen[c] = 1
                cyc_list.append(c)
                placed += 1
                x = W1I[ee]
                if q < d - 1:
                    ee = W2[x]
            if ok:
                stats["nodes"] += 1
                v2, t2 = value + d - 5, text + str(d)
                if v2 >= vmin and len(cyc_list) % 5 == 0:
                    stats["paths"] += 1
                    fs = fits(cyc_list)
                    if fs:
                        stats["fit"] += 1
                        n_str = len(rule_strings(t2)) if rows + 1 <= 12 else -1
                        f.write(json.dumps({"route": t2, "rows": rows + 1, "cycles": len(cyc_list), "value": v2,
                                            "rules": len(fs), "strings": n_str}) + "\n")
                        f.flush()
                if rows + 1 < lmax:
                    for j in JO:
                        rec(JT[j][x], t2 + ("" if j == "321" else "[" + j + "]"), rows + 1, v2)
            for _ in range(placed):
                seen[cyc_list.pop()] = 0

    rec(0, "", 0, 0)
    return stats


if __name__ == "__main__":
    lmax, vmin, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    t0 = time.time()
    st = census(lmax, vmin, out)
    print("rows <=", lmax, "value >=", vmin, st, round(time.time() - t0, 1), "s", flush=True)
