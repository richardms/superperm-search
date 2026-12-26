"""Complete lists of main paths, finished with loops and whole 3-cycles together.

    python experiments/mixed_finish/mixed_run.py list MMAX VMIN LEVEL JOINS ROWS OUT.jsonl [PART NPARTS]
    python experiments/mixed_finish/mixed_run.py decide OUT.jsonl PROCS SECONDS IN.jsonl [IN.jsonl ...]

`list` uses experiments/every_path/allpaths.py for every main path of value VMIN and more with up to MMAX rows (rows
ROWS, joins JOINS, no symmetry asked), whatever the remainder of its value on division by 5.  A main path of value K
with b whole 3-cycles gives T = K - b and b leaves the remainder of K, so b runs over K mod 5, K mod 5 + 5, ... up to
K - LEVEL (LEVEL 15 is 5,905, 20 is 5,904); b = 0 is left out, that is docs/every_path.md.  OUT gets one line for
every main path and b, one of each mirror pair (the smaller text), if the main path passes the first test;
OUT.counts.json the numbers listed and passing in both directions.

The first test is the one for loops alone: every 1-cycle off the path lies in a loop that meets the path at most once.
Whole 3-cycles cannot help a 1-cycle that fails it.  A whole 3-cycle through a 1-cycle v contains two whole loops
through v (one row of each of its two walks), so if every loop through v meets the path twice, every 3-cycle through v
does too.

`decide` runs mixed.py on every line that OUT does not have yet and appends one line each; it can be stopped and
started again.  Parts of a list that were cut off must be listed again before.
"""
from __future__ import annotations

import collections
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "every_path"))
sys.path.insert(0, str(ROOT / "experiments" / "mixed_finish"))

import mixed  # noqa: E402
from superperm.routes import mirror  # noqa: E402


def counts_of_threes(value: int, level: int) -> range:
    """The numbers of whole 3-cycles, one or more, that a main path of this value can have at T >= level."""
    return range(value % 5 or 5, value - level + 1, 5)


def listed(mmax, vmin, level, joins, rows, part=0, nparts=1):
    """(lines to decide, {(rows, value): [listed, passing]} in both directions, steps)"""
    import allpaths
    found, hist, nodes = allpaths.grow(mmax, vmin, joins, rows, part, nparts, any_value=True)
    lines = [dict(route=text, value=value, rows=nrows, count=b) for text, value, nrows, _ in found
             if text <= mirror(text) for b in counts_of_threes(value, level)]
    return lines, hist, nodes


def one(job):
    line, seconds = job
    r = mixed.finish(line["route"], line["count"], seconds)
    return dict(r, rows=line["rows"], limit=seconds)


def decide(out, procs, seconds, lines):
    done = set()
    if Path(out).exists():
        done = {(d["route"], d["count"]) for d in map(json.loads, open(out))}
    todo = [(d, seconds) for d in lines if (d["route"], d["count"]) not in done]
    print(len(lines), "lines,", len(todo), "to decide", flush=True)
    tally, t0 = collections.Counter(), time.time()
    with Pool(procs) as pool, open(out, "a") as fh:
        for i, r in enumerate(pool.imap_unordered(one, todo, chunksize=1)):
            fh.write(json.dumps(r) + "\n")
            fh.flush()
            tally[r["value"], r["count"], r["result"]] += 1
            if r["result"] == "works":
                print("WORKS", r["length"], r["route"], r["count"], flush=True)
            if (i + 1) % 200 == 0:
                print(i + 1, dict(tally), round(time.time() - t0), "s", flush=True)
    print("done", dict(tally), round(time.time() - t0), "s", flush=True)


if __name__ == "__main__":
    mode, args = sys.argv[1], sys.argv[2:]
    if mode == "list":
        import allpaths
        mmax, vmin, level = int(args[0]), int(args[1]), int(args[2])
        joins, rows, out = allpaths.join_codes(args[3]), [int(c) for c in args[4]], args[5]
        part, nparts = (int(args[6]), int(args[7])) if len(args) > 6 else (0, 1)
        t0 = time.time()
        lines, hist, nodes = listed(mmax, vmin, level, joins, rows, part, nparts)
        with open(out, "w") as fh:
            for d in lines:
                fh.write(json.dumps(d) + "\n")
        with open(out + ".counts.json", "w") as fh:
            json.dump(dict(mmax=mmax, vmin=vmin, level=level, joins=joins, rows=rows, part=part, nparts=nparts,
                           nodes=int(nodes), lines=len(lines), seconds=round(time.time() - t0, 1),
                           counts=[[*k, *v] for k, v in sorted(hist.items())]), fh)
        print(f"part {part} of {nparts}: {nodes} steps, {sum(a for a, _ in hist.values())} listed, "
              f"{sum(b for _, b in hist.values())} pass, {len(lines)} lines, {time.time() - t0:.0f} s", flush=True)
    elif mode == "decide":
        decide(args[0], int(args[1]), float(args[2]), [json.loads(x) for f in args[3:] for x in open(f)])
    else:
        raise SystemExit(__doc__)
