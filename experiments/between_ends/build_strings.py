"""Write out and check the strings of working main paths (issue 50).

Each route is finished again with `settle`, the string is built and checked to hold every permutation and to
have the length its value predicts.  One line per distinct string (up to renaming the symbols and reading
direction), with the string in canonical form.

usage: build_strings.py IN.jsonl OUT.jsonl      IN has a "route" on each line (lines with a "result" other
                                               than "works" are skipped)
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from superperm.corpus import canonical  # noqa: E402
from superperm.evaluator import is_superpermutation  # noqa: E402
from superperm.forest import settle  # noqa: E402
from superperm.routes import build_string, lay, parse  # noqa: E402

if __name__ == "__main__":
    seen = {}
    tally = collections.Counter()
    with open(sys.argv[2], "w") as out:
        for line in open(sys.argv[1]):
            r = json.loads(line)
            if r.get("result", "works") != "works":
                continue
            text = r["route"]
            res, loops, nodes = settle(text, 7, 0, 1_000_000)
            assert res == "works", text
            w = build_string(text, loops, 7, 0)
            assert w is not None and is_superpermutation(w, 7)
            la = lay(text, 7)
            assert len(w) == 5908 - la.score // 5, (len(w), la.score)
            c = canonical(w)
            if c in seen:
                tally["written twice"] += 1
                continue
            seen[c] = text
            visits = [w[i:i + 7] for i in range(len(w) - 6) if len(set(w[i:i + 7])) == 7]
            out.write(json.dumps({"length": len(w), "route": text, "rows": len(parse(text)), "cycles": len(la.cycles),
                                  "loops": len(loops), "score": la.score, "repeats": len(visits) - 5040, "string": c}) + "\n")
            tally[(len(w), len(parse(text)))] += 1
    print(len(seen), "distinct strings; (length, rows):", sorted((k, v) for k, v in tally.items() if k != "written twice"),
          "written twice:", tally["written twice"])
