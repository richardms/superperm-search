"""Pack the verdicts of a run into data/long_paths.

    python pack.py NAME OUTDIR DECIDED.jsonl KEPT.jsonl COUNTS.json MINROWS MAXROWS

KEPT.jsonl and COUNTS.json come from collect.py, DECIDED.jsonl from
experiments/long_palindromes/decide.py on KEPT.jsonl.  Writes
OUTDIR/verdicts_NAME.jsonl.gz (one line for each main path, sorted by rows and
text) and OUTDIR/counts_NAME.json.  Every main path of KEPT must have exactly
one verdict, every main path must have MINROWS to MAXROWS rows, the run must reach MAXROWS, and KEPT must hold
exactly the number of main paths that COUNTS gives for each of these numbers of rows.  Nothing is written before
every check has passed, so a refused call leaves earlier files as they were.
"""
import gzip
import hashlib
import json
import os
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


def main(name, outdir, decided, kept, counts, minrows, maxrows):
    minrows, maxrows = int(minrows), int(maxrows)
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
    c = json.load(open(counts))
    assert c["mmax"] >= maxrows and all(minrows <= r["rows"] <= maxrows for r in rows)
    lo = minrows
    assert [b["rows"] for b in c["by_rows"] if minrows <= b["rows"] <= maxrows] == list(range(minrows, maxrows + 1))
    by = []
    for b in c["by_rows"]:
        if not lo <= b["rows"] <= maxrows:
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
    c["rows_from"], c["rows_to"] = minrows, maxrows
    c["main_paths"] = len(rows)
    c["results"] = dict(sorted(Counter(r["result"] for r in rows).items()))
    c["median_steps"] = steps[len(steps) // 2]
    c["most_steps"] = steps[-1]
    c["verdicts_sha256"] = hashlib.sha256(text.encode()).hexdigest()
    # every check is done: write both files beside their places, then put them there
    places = [f"{outdir}/verdicts_{name}.jsonl.gz", f"{outdir}/counts_{name}.json"]
    with open(places[0] + ".tmp", "wb") as raw, \
            gzip.GzipFile(f"verdicts_{name}.jsonl", "wb", fileobj=raw, mtime=0) as f:
        f.write(text.encode())
    with open(places[1] + ".tmp", "w") as f:
        json.dump(c, f, indent=1)
        f.write("\n")
    assert gzip.open(places[0] + ".tmp", "rb").read() == text.encode()
    for place in places:
        os.replace(place + ".tmp", place)
    print(len(rows), "main paths", c["results"])


if __name__ == "__main__":
    main(*sys.argv[1:8])
