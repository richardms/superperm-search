"""Closed chains cut open: a main path with the same rows (issue 112).

    python experiments/chain_parts/cut_open.py count [CATALOGUE]
    python experiments/chain_parts/cut_open.py run OUT.jsonl CAP SAT_SECONDS [PART NPARTS] [values=10,15,20,25]
                                               [catalogue=FILE]

A closed chain cut at one of its joins is a main path with the same rows.  Cut at a three-letter join it has the
chain's value, at a four-letter join 5 more.  The catalogue (default data/chain_parts/catalogue_u22.jsonl.gz: units
of at most 22 rows walked one to six times, to 114 rows) gives, for the chains whose value is a multiple of 5, the
main paths of value 10, 15, 20 and 25; a main path and its mirror image count once.

count   the different main paths by value, with their fewest and most rows
run     the ordinary finish of each (loops only): the first test, the search up to CAP steps, the SAT finisher.
        One line a main path; a restart with the same OUT skips the main paths that have a line.
"""
from __future__ import annotations

import collections
import gzip
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in (ROOT, HERE, HERE.parent / "sat_finish"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import parts  # noqa: E402
from one_change import rows_of, text_of  # noqa: E402
from superperm.routes import lay, mirror  # noqa: E402

CATALOGUE = ROOT / "data" / "chain_parts" / "catalogue_u22.jsonl.gz"


def catalogue(path=CATALOGUE) -> list[dict]:
    """the chains of the catalogue whose value is a multiple of 5, each text once, largest value first"""
    opener = gzip.open if str(path).endswith(".gz") else open
    chains, seen = [], set()
    with opener(path, "rt") as fh:
        for x in fh:
            d = json.loads(x)
            text = d["unit"] * d["k"]
            if text in seen or d["chain_value"] % 5:
                continue
            seen.add(text)
            chains.append(dict(d, text=text))
    chains.sort(key=lambda d: (-d["chain_value"], d["rows"], d["text"]))
    return chains


def cuts(text: str, turns: int, chain_value: int):
    """(main path, its value, the row after which the chain is cut) for every join of one unit of the chain"""
    rows = rows_of(text)
    for cut in range(len(rows) // turns):
        new = rows[cut + 1:] + rows[:cut + 1]
        yield text_of(new), chain_value + 5 * (len(rows[cut][1]) - 3), cut


def main_paths(chains):
    """the different main paths (one of a text and its mirror image), in the order of the catalogue"""
    seen = set()
    for d in chains:
        for route, value, cut in cuts(d["text"], d["k"], d["chain_value"]):
            canon = min(route, mirror(route))
            if canon in seen:
                continue
            seen.add(canon)
            yield dict(route=route, rows=d["rows"], value=value, chain=d["text"], chain_value=d["chain_value"],
                       turns=d["k"], cut=cut)


def one(line: dict, cap: float, sat: float) -> dict:
    kM = lay(line["route"], 7, 0)
    if kM is None or int(kM.score) != line["value"]:
        raise AssertionError("not a main path of the value: " + line["route"])
    pr = parts.tree_problem(kM)
    if pr is None:
        return dict(line, result="first test")
    hm, use, on = pr
    t1 = time.time()
    res, chosen, tool, steps = parts.decide(hm, on, cap, sat, 1)
    line = dict(line, result=res, tool=tool, steps=int(steps), seconds=round(time.time() - t1, 1))
    if res == "works":
        loops = sorted(int(use[o]) for o in chosen)
        w = parts.build(line["route"], [], loops)
        line.update(loops=loops, length=len(w) if w else None, string=w)
    return line


if __name__ == "__main__":
    opt = dict(a.split("=") for a in sys.argv[2:] if "=" in a)
    args = [a for a in sys.argv[2:] if "=" not in a]
    if sys.argv[1] == "count":
        chains = catalogue(args[0] if args else CATALOGUE)
        c, lo, hi = collections.Counter(), {}, {}
        for d in main_paths(chains):
            c[d["value"]] += 1
            lo[d["value"]] = min(lo.get(d["value"], 999), d["rows"])
            hi[d["value"]] = max(hi.get(d["value"], 0), d["rows"])
        print(len(chains), "chains;", {v: (c[v], lo[v], hi[v]) for v in sorted(c)})
    else:
        out, cap, sat = args[0], float(args[1]), float(args[2])
        part, nparts = (int(args[3]), int(args[4])) if len(args) > 3 else (0, 1)
        values = [int(v) for v in opt.get("values", "10,15,20,25").split(",")]
        done = set()
        try:
            for x in open(out):
                done.add(json.loads(x)["route"])
        except FileNotFoundError:
            pass
        tot, t0 = {}, time.time()
        with open(out, "a") as fh:
            for i, d in enumerate(main_paths(catalogue(opt.get("catalogue", CATALOGUE)))):
                if d["value"] not in values or i % nparts != part or d["route"] in done:
                    continue
                line = one(d, cap, sat)
                if line["result"] == "works":
                    print("WORKS", line["length"], line["route"], flush=True)
                key = f"value {d['value']} {line['result']}"
                tot[key] = tot.get(key, 0) + 1
                fh.write(json.dumps(line) + "\n")
                fh.flush()
        print("done", dict(sorted(tot.items())), f"{time.time() - t0:.0f} s", flush=True)
