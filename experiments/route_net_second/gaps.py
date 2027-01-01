"""Cut gaps from the second family's main paths, no two with the same surroundings.

usage: gaps.py FAMILY.json OUT.jsonl [LONG.jsonl]

The 250 main paths are variations of each other, so most gaps repeat. Two gaps count as one when the missing rows and
the three rows on each side are the same, in either reading direction. Every different gap is listed once (on a random
path that has it), then up to PER of each size, fixed or with an open end, are drawn.
LONG.jsonl gets 80 more fixed gaps of 16 to 31 rows that are not in OUT.jsonl, for the equal-time run."""
import collections
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from superperm import routes as R  # noqa: E402

PER = {(3, False): 80, (4, False): 80, (5, False): 40, (3, True): 24, (4, True): 24}
SIZES = {3: range(4, 8), 4: range(8, 16), 5: range(16, 32)}
rng = random.Random(7)
seen = collections.defaultdict(dict)
paths = [x["route"] for x in json.load(open(sys.argv[1]))]
rng.shuffle(paths)
for p in paths:
    for text in (p, R.mirror(p)):
        rows = R.parse(text)
        for level, sizes in SIZES.items():
            for size in sizes:
                for i in range(1, len(rows) - size + 1):
                    j = i + size
                    a = R.unparse([*rows[max(0, i - 3):j + 3][:-1], (rows[min(len(rows), j + 3) - 1][0], "")])
                    key = (min(a, R.mirror(a)), size, min(i, len(rows) - j, 3))
                    seen[level, j == len(rows)].setdefault(key, (text, i, j))
with open(sys.argv[2], "w") as f:
    for k in sorted(seen):
        got = list(seen[k].values())
        pick = rng.sample(got, min(PER.get(k, 0), len(got)))
        if k == (5, False):
            long = random.Random(8).sample([g for g in got if g not in pick], 80)
        print("rows", SIZES[k[0]], "open end" if k[1] else "fixed", len(got), "different,", len(pick), "drawn")
        for text, i, j in pick:
            f.write(json.dumps({"text": text, "from": i, "to": j, "level": k[0], "open_end": k[1], "family": "second",
                                "rows": len(R.parse(text))}) + "\n")
if len(sys.argv) > 3:
    with open(sys.argv[3], "w") as f:
        for text, i, j in long:
            f.write(json.dumps({"text": text, "from": i, "to": j, "level": 5, "open_end": False, "family": "second",
                                "rows": len(R.parse(text))}) + "\n")
