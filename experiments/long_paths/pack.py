"""Pack the verdicts of a run into data/long_paths.

    python pack.py NAME OUTDIR DECIDED.jsonl KEPT.jsonl COUNTS.json

KEPT.jsonl and COUNTS.json come from collect.py, DECIDED.jsonl from
experiments/long_palindromes/decide.py on KEPT.jsonl.  Writes
OUTDIR/verdicts_NAME.jsonl.gz (one line for each main path, sorted by rows and
text) and OUTDIR/counts_NAME.json.  Every main path of KEPT must have exactly
one verdict.
"""
import gzip
import hashlib
import json
import sys
from collections import Counter


def tokens(route):
    out, i = [], 0
    while i < len(route):
        if route[i] == "[":
            j = route.index("]", i)
            out.append(route[i:j + 1])
            i = j + 1
        else:
            out.append(route[i])
            i += 1
    return out


def mirror(route):
    return "".join(reversed(tokens(route)))


def main(name, outdir, decided, kept, counts):
    want = {}
    for line in open(kept):
        r = json.loads(line)
        assert r["route"] not in want
        want[r["route"]] = r
    got = {}
    for line in open(decided):
        r = json.loads(line)
        assert r["route"] in want and r["route"] not in got, r["route"]
        w = want[r["route"]]
        assert (r["rows"], r["value"]) == (w["rows"], w["value"])
        got[r["route"]] = dict(route=r["route"], rows=r["rows"], value=r["value"],
                               palindrome=mirror(r["route"]) == r["route"],
                               result=r["result"], tool=r["tool"], steps=r.get("steps"))
    assert len(got) == len(want), (len(got), len(want))
    rows = sorted(got.values(), key=lambda r: (r["rows"], r["route"]))
    text = "".join(json.dumps(r) + "\n" for r in rows)
    with gzip.GzipFile(f"{outdir}/verdicts_{name}.jsonl.gz", "wb", mtime=0) as f:
        f.write(text.encode())
    c = json.load(open(counts))
    lo = min(r["rows"] for r in rows)
    by = []
    for b in c["by_rows"]:
        if b["rows"] < lo:
            continue
        mine = [r for r in rows if r["rows"] == b["rows"]]
        assert len(mine) == b["different"]
        assert sum(r["palindrome"] for r in mine) == b["palindromes"]
        b = dict(b)
        b["value_25"] = sum(r["value"] == 25 for r in mine)
        b["results"] = dict(sorted(Counter(r["result"] for r in mine).items()))
        b["tools"] = dict(sorted(Counter(r["tool"] for r in mine).items()))
        b["most_steps"] = max((r["steps"] or 0) for r in mine)
        by.append(b)
    steps = sorted((r["steps"] or 0) for r in rows)
    c["by_rows"] = by
    c["all_rows_different"] = c.pop("different")
    c["main_paths"] = len(rows)
    c["results"] = dict(sorted(Counter(r["result"] for r in rows).items()))
    c["median_steps"] = steps[len(steps) // 2]
    c["most_steps"] = steps[-1]
    c["verdicts_sha256"] = hashlib.sha256(text.encode()).hexdigest()
    with open(f"{outdir}/counts_{name}.json", "w") as f:
        json.dump(c, f, indent=1)
        f.write("\n")
    print(len(rows), "main paths", c["results"])


if __name__ == "__main__":
    main(*sys.argv[1:6])
