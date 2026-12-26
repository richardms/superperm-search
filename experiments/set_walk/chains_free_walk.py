"""The symmetric closed chains with a finish on file (issue 48): is the cut chain the cheapest walk through its set?

    python experiments/set_walk/chains_free_walk.py OUT.jsonl [CAP 2e8]

`data/sym_chains/symmetric_strings.jsonl` gives each chain as a unit and the number of copies, not as a main path, so
`run_sets.py` did not see these sets.  Here each chain is cut at its closing join and laid as a main path; then every
main path of lower cost through the same 1-cycles is searched from every start (`rewalk.search`, joins of up to five
letters), beginning at the fewest rows the set can be cut into.  One line for each chain: `least_rows`, `tries`
([cost, walks found, starts out of steps, steps] for each cost tried) and, if there is one, `better`.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

from rewalk import N, cost_of, lay, least_rows, search  # noqa: E402


def cut_chains(path=ROOT / "data" / "sym_chains" / "symmetric_strings.jsonl"):
    """[(length of the string on file, copies, unit, the chain cut at its closing join)], one for each chain."""
    seen = {}
    for line in open(path):
        r = json.loads(line)
        seen.setdefault((r["unit"], r["k"]), r["length"])
    out = []
    for (unit, k), length in seen.items():
        text = unit * k
        m = re.search(r"\[\d+\]$", text)
        out.append((length, k, unit, text[:m.start()] if m else text))
    return out


def one(cut: str, cap: int = 2 * 10**8) -> dict:
    laid = lay(cut, N, 0)
    S, cost = sorted(laid.cycles), cost_of(cut)
    base, proved = least_rows(S, 120, 1)
    line = {"cut": cut, "size": len(S), "cost": cost, "value": int(laid.score), "least_rows": base, "proved": proved,
            "tries": []}
    for c in range(base, cost):
        res = search(S, c, five=True, cap=cap, procs=1)
        line["tries"].append([c, res["found"], len(res["out_of_steps"]), res["steps"]])
        if res["found"]:
            line["better"] = {"cost": c, "value": len(S) - 5 * c, "walk": list(res["walks"][0])}
            break
        if res["out_of_steps"]:
            line["open_from"] = c
            break
    return line


if __name__ == "__main__":
    out = sys.argv[1]
    cap = int(float(sys.argv[2])) if len(sys.argv) > 2 else 2 * 10**8
    done = {json.loads(x)["cut"] for x in open(out)} if os.path.exists(out) else set()
    with open(out, "a") as fh:
        for length, k, unit, cut in sorted(cut_chains(), key=lambda c: (len(c[3]), c[3])):
            if cut in done:
                continue
            t = time.time()
            line = dict(length=length, k=k, unit=unit, **one(cut, cap), seconds=round(time.time() - t, 1))
            fh.write(json.dumps(line, default=str) + "\n")
            fh.flush()
            print(length, k, unit, line["size"], line["cost"], line["least_rows"],
                  "BETTER" if "better" in line else "open" if "open_from" in line else "the cut chain is the cheapest",
                  flush=True)
