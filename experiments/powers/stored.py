"""Verdicts that earlier issues already have for main paths of this folder's lists.

    python experiments/powers/stored.py STORED.jsonl TODO.jsonl PART.jsonl [PART.jsonl ...]

Two ways to find one:

- by its text: the palindromes of issues 94 and 102, the cut chains of issue 103 and the SAT finisher's files of
  issue 82 hold a verdict for any finish;
- by its unit: if all connectors are the same join and the renaming from one copy to the next has order R, the
  main path is a closed chain of issue 48, cut open at that join.  A finish depends only on the set of 1-cycles,
  so the chain's verdict for any finish is the main path's.

STORED gets one line (route, rows, value, result, tool, source) for every main path of the parts that passes the
first test and has a proof on file, TODO the lines of the others.
"""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments" / "long_rings"))

from from_issue_48 import canon, verdicts  # noqa: E402

BY_TEXT = ["long_palindromes/verdicts_pure.jsonl.gz", "long_palindromes/verdicts_ends.jsonl.gz",
           "long_palindromes/verdicts_pure_value10.jsonl.gz", "long_rings/verdicts_half_turn.jsonl.gz",
           "near_mirror/verdicts_four_letter_joins.jsonl.gz", "sat_finish/mirror_value15_any_finish.jsonl.gz",
           "sat_finish/mirror_value15_42_to_47_rows_any_finish.jsonl.gz"]


def by_text():
    """{route: (result, file)} for the proofs on file"""
    out = {}
    for name in BY_TEXT:
        f = ROOT / "data" / name
        if f.exists():
            for line in gzip.open(f, "rt"):
                r = json.loads(line)
                if r["result"] in ("dead", "works") and r["route"] not in out:
                    out[r["route"]] = (r["result"], name)
    return out


def chain_key(r):
    """the key of from_issue_48.verdicts() if all connectors are one join, else None"""
    con = r["connectors"]
    if len(set(con)) != 1:
        return None
    return r["copies"], canon(r["unit"] + ("" if con[0] == "321" else "[" + con[0] + "]"))


if __name__ == "__main__":
    texts, chains = by_text(), verdicts()
    n = k = 0
    with open(sys.argv[1], "w") as fs, open(sys.argv[2], "w") as ft:
        for part in sys.argv[3:]:
            for line in open(part):
                r = json.loads(line)
                if not r["first_test"]:
                    continue
                n += 1
                hit = texts.get(r["route"])
                key = chain_key(r)
                if hit is None and key in chains and chains[key][0] in ("dead", "works"):
                    hit = chains[key]
                if hit is None:
                    ft.write(line)
                    continue
                k += 1
                fs.write(json.dumps({"route": r["route"], "rows": r["rows"], "value": r["value"], "result": hit[0],
                                     "tool": "stored", "source": hit[1]}) + "\n")
    print(n, "pass the first test,", k, "have a proof on file")
