"""Verdicts that issue 48 already has for closed chains of this list (units of at most 24 rows).

    python experiments/long_rings/from_issue_48.py OUT.jsonl PART.jsonl [PART.jsonl ...]

A chain is looked up in data/sym_chains/chains_all4_m24.jsonl.gz, its CP-SAT file, the files of the five-fold
chains and the SAT finisher's file data/sat_finish/two_fold_chains.jsonl by its unit, up to the row it is walked
from and up to its mirror image.
Writes one line (route, rows, value, result, tool, source) for every chain of the parts that passes the first test
and has a verdict there.
"""
from __future__ import annotations

import gzip
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from superperm.routes import _mirror_code  # noqa: E402

STORED = ROOT / "data" / "sym_chains"


def pairs(unit):
    return [(int(d), j or "321") for d, j in re.findall(r"(\d)(?:\[(\d+)\])?", unit)]


def canon(unit):
    """a closed chain up to the row it is walked from and up to its mirror image"""
    p = pairs(unit)
    m = len(p)
    q = [(p[(m - 1 - i) % m][0], _mirror_code(p[(m - 2 - i) % m][1])) for i in range(m)]
    return min(tuple(s[t:] + s[:t]) for s in (p, q) for t in range(m))


def verdicts():
    """{(order, canonical unit): (result, file)}; a proof of the CP-SAT file replaces an "open" of the first file"""
    out = {}
    for name, opener in (("chains_all4_m24.jsonl.gz", gzip.open), ("chains_all4_m24_cp.jsonl", open),
                         ("chains_all4_m24_fivefold.jsonl.gz", gzip.open),
                         ("chains_all4_m20_fivefold_low.jsonl.gz", gzip.open),
                         ("chains_all4_m20_fivefold_low_cp.jsonl", open)):
        for line in opener(STORED / name, "rt"):
            r = json.loads(line)
            key = (r["k"], canon(r["unit"]))
            if key not in out or out[key][0] == "open":
                out[key] = (r["any"], "sym_chains/" + name)
    for line in open(ROOT / "data" / "sat_finish" / "two_fold_chains.jsonl"):     # the two that CP-SAT left open
        r = json.loads(line)
        key = (2, canon(r["chain"].split(" x2")[0]))
        if out[key][0] == "open":
            out[key] = (r["result"], "sat_finish/two_fold_chains.jsonl")
    return out


if __name__ == "__main__":
    known = verdicts()
    n = 0
    with open(sys.argv[1], "w") as fh:
        for part in sys.argv[2:]:
            for line in open(part):
                r = json.loads(line)
                key = (r["k"], canon(r["unit"]))
                if r["first_test"] and key in known and known[key][0] in ("dead", "works"):
                    fh.write(json.dumps({"route": r["route"], "rows": r["rows"], "value": r["value"],
                                         "result": known[key][0], "tool": "stored", "source": known[key][1]}) + "\n")
                    n += 1
    print(n, "verdicts from issue 48")
